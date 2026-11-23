const encode = value => new TextEncoder().encode(value);
const hex = value => Array.from(new Uint8Array(value), b => b.toString(16).padStart(2, '0')).join('');
const digest = async value => hex(await crypto.subtle.digest('SHA-256', encode(value)));
const fail = (message, status = 400) => Object.assign(new Error(message), { status });
const MINUTE = 60000;
export function emailAddress(value) {
  if (typeof value !== 'string') throw fail('Enter an email address that can receive the code.');
  const email = value.trim().toLowerCase();
  if (email.length > 254 || !/^[a-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[a-z0-9!#$%&'*+/=?^_`{|}~-]+)*@(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,63}$/.test(email))
    throw fail('Enter a valid email address.');
  let [local, domain] = email.split('@');
  if (domain === 'gmail.com' || domain === 'googlemail.com') { local = local.split('+')[0].replaceAll('.', ''); domain = 'gmail.com'; }
  if (!local) throw fail('Enter a valid email address.');
  return { address: email, identity: local + '@' + domain, hint: local.slice(0, 2) + '***@' + domain };
}
function same(a, b) {
  let diff = a.length ^ b.length;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ (b.charCodeAt(i) || 0);
  return diff === 0;
}
export class EmailAuth {
  constructor(storage, env) { this.storage = storage; this.env = env; }
  configured() {
    return Boolean(this.env.RESEND_API_KEY && this.env.GUANXIN_EMAIL_FROM && this.env.GUANXIN_EMAIL_ENABLED === 'true');
  }
  async identity(value) {
    const email = emailAddress(value);
    return { ...email, hash: await digest('guanxin-email:' + email.identity) };
  }
  async codeHash(nonce, code) {
    const key = await crypto.subtle.importKey('raw', encode(this.env.RESEND_API_KEY), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
    return hex(await crypto.subtle.sign('HMAC', key, encode(nonce + ':' + code)));
  }
  async send(request, payload, rate) {
    if (!this.configured()) throw fail('Email registration is not available yet. Existing users can still sign in.', 503);
    const email = await this.identity(payload.email);
    if (typeof payload.request_id !== 'string' || !/^[a-zA-Z0-9-]{16,80}$/.test(payload.request_id)) throw fail('The request ID is invalid. Try again.');
    await rate(request, 'email-send', 5, 60 * MINUTE);
    const key = 'email-code:' + email.hash, nonce = crypto.randomUUID();
    const bytes = crypto.getRandomValues(new Uint32Array(1));
    while (bytes[0] >= 4294000000) crypto.getRandomValues(bytes);
    const code = String(bytes[0] % 1000000).padStart(6, '0');
    const codeHash = await this.codeHash(nonce, code), now = Date.now();
    const reservation = await this.storage.transaction(async tx => {
      if (await tx.get('email-account:' + email.hash)) throw fail('This email is already registered. Sign in with your email and original password.', 409);
      const old = await tx.get(key);
      if (old?.requestId === payload.request_id && old.status === 'sent' && old.expires > now) return false;
      if (old && now - old.sentAt < MINUTE) throw fail('Wait 60 seconds before requesting a new code.', 429);
      const window = old && now - old.windowStart < 60 * MINUTE ? { start: old.windowStart, count: old.sentCount } : { start: now, count: 0 };
      if (window.count >= 3) throw fail('This email has reached the hourly code limit. Try again later.', 429);
      const today = new Date(now).toISOString().slice(0, 10), daily = await tx.get('email-send-day');
      const count = daily?.day === today ? daily.count : 0;
      if (count >= 100) throw fail('The daily email limit has been reached. Try again tomorrow.', 429);
      await tx.put('email-send-day', { day: today, count: count + 1 });
      await tx.put(key, { nonce, hash: codeHash, requestId: payload.request_id,
        status: 'sending', sentAt: now, expires: now + 10 * MINUTE, attempts: 0, windowStart: window.start, sentCount: window.count + 1 });
      return true;
    });
    if (!reservation) return { ok: true, retry_after: 60, expires_in: 600 };
    const controller = new AbortController(), timer = setTimeout(() => controller.abort(), 12000);
    let sent = false;
    try {
      const response = await fetch('https://api.resend.com/emails', { method: 'POST', redirect: 'manual', signal: controller.signal,
        headers: { Authorization: 'Bearer ' + this.env.RESEND_API_KEY, 'Content-Type': 'application/json', 'Idempotency-Key': 'guanxin-email-' + nonce },
        body: JSON.stringify({ from: this.env.GUANXIN_EMAIL_FROM, to: [email.address], subject: 'Your Guanxin Tarot verification code',
          text: 'Your verification code is ' + code + '. It expires in 10 minutes. If you did not request it, you can ignore this email.' }) });
      const data = await response.json();
      sent = response.ok && typeof data.id === 'string' && data.id.length > 0;
    } catch { /* Never expose provider credentials, responses or codes to the caller. */ }
    finally {
      clearTimeout(timer);
      await this.storage.transaction(async tx => { const current = await tx.get(key); if (current?.nonce === nonce) { current.status = sent ? 'sent' : 'failed'; await tx.put(key, current); } });
    }
    if (!sent) throw fail('The email could not be sent. Try again in a moment.', 502);
    return { ok: true, retry_after: 60, expires_in: 600 };
  }
  async proof(payload) {
    if (!this.configured()) throw fail('Email registration is not available yet. Existing users can still sign in.', 503);
    const email = await this.identity(payload.email), key = 'email-code:' + email.hash;
    if (typeof payload.email_code !== 'string' || !/^\d{6}$/.test(payload.email_code)) throw fail('Enter the six-digit code from your email.');
    const current = await this.storage.get(key);
    return { ...email, key, nonce: current?.nonce, codeHash: current ? await this.codeHash(current.nonce, payload.email_code) : '' };
  }
  async consume(tx, proof) {
    const current = await tx.get(proof.key);
    if (!current || current.status !== 'sent' || current.expires <= Date.now() || current.nonce !== proof.nonce)
      return 'This code has expired or is unavailable. Request a new one.';
    if (current.attempts >= 5) return 'Too many incorrect attempts. Request a new code.';
    current.attempts++;
    if (!same(current.hash, proof.codeHash)) { await tx.put(proof.key, current); return 'The code is incorrect. Check your email. After five attempts, request a new code.'; }
    if (await tx.get('email-account:' + proof.hash)) return 'This email is already registered. Sign in with your email and original password.';
    current.status = 'used'; delete current.hash;
    await tx.put(proof.key, current);
    return null;
  }
}
