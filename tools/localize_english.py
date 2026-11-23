from pathlib import Path
import json,re
root=Path('.')
loc=json.loads((root/'en/locale.json').read_text(encoding='utf-8'))
rx=re.compile(r'[\u3400-\u9fff\u3000-\u303f\uff01-\uff60“”‘’…·—～（）↑↓↗](?:[\u3400-\u9fff\u3000-\u303f\uff01-\uff60“”‘’…·—～（）↑↓↗A-Za-z0-9 /+%!?;:\-–.,]*[\u3400-\u9fff\u3000-\u303f\uff01-\uff60“”‘’…·—～（）↑↓↗A-Za-z0-9%!?;:.,])?')
han=re.compile(r'[\u3400-\u9fff]')
local_regex={
    '复合|挽回|分手|前任': r'\b(reconcile|break[ -]?up|my ex|get back together)\b',
    '辞职|跳槽|换工作|离职|offer|面试': r'\b(resign|quit|change jobs|leave my job|offer|interview)\b',
    '喜欢|爱我|他.*想|她.*想|对方|暧昧|表白': r'\b(crush|likes? me|loves? me|feel about me|attraction)\b',
    '选择|要不要|该不该|是否|怎么办': r'\b(should i|whether|choose|choice|decide)\b',
    '焦虑|迷茫|压力|疲惫|难过|开心|状态': r'\b(anxiety|anxious|lost|stress\w*|exhaust\w*|sad|happy)\b',
    '暗恋|暧昧|喜欢|爱我|表白': r'\b(crush|likes? me|loves? me|attraction)\b',
    '二选一|选项|要不要|该不该|跳槽|辞职|去留': r'\b(two options|option [ab]|should i|change jobs|resign|quit|stay or leave)\b',
    '职业目标|理想工作|职业规划': r'\b(career goals?|dream job|career plan)\b',
    '不顺|困难|卡住|加班|压力|问题': r'\b(difficult\w*|stuck|overtime|stress\w*|problem\w*)\b',
}
loc.update({'通用':'General','深入':'In-depth','全部':'All','理解彼此':'Understanding Each Other','职业选择':'Career Choices','面对选择':'Making a Choice','照顾当下':'Caring for Yourself','关系修复':'Repairing a Relationship'})
def translate(m):
    key=m[0]
    if not han.search(key):return key
    return loc.get(key,key).translate(str.maketrans({'"':'”',"'":'’',chr(96):'’','<':'&lt;','>':'&gt;','\\':'/','\n':' ','\r':' '}))
def replace(text,a,b):
    if a not in text: raise ValueError(a)
    return text.replace(a,b,1)
source=(root/'index.html').read_text(encoding='utf-8')
source=source.replace('<html lang="zh-CN">','<html lang="en">')
source=re.sub(r'<title>[^<]*</title>','<title>Guanxin Tarot | The Inner Observatory</title><meta name="description" content="Explore a question, choose from 26 tarot spreads, and draw from all 78 Rider–Waite–Smith cards."><meta property="og:type" content="website"><meta property="og:title" content="Guanxin Tarot | The Inner Observatory"><meta property="og:description" content="Explore a question, choose from 26 tarot spreads, and draw from all 78 Rider–Waite–Smith cards."><meta property="og:url" content="https://tarot.ruichi0201.cn/en/"><meta property="og:image" content="https://tarot.ruichi0201.cn/assets/rws/17.webp"><link rel="canonical" href="https://tarot.ruichi0201.cn/en/"><link rel="alternate" hreflang="en" href="https://tarot.ruichi0201.cn/en/"><link rel="alternate" hreflang="zh-CN" href="https://tarot.ruichi0201.cn/">',source,count=1)
source=source.replace('<a href="/en/" lang="en" hreflang="en">English</a>','<a href="/" lang="zh-CN" hreflang="zh-CN">&#31616;&#20307;&#20013;&#25991;</a>')
source=re.sub(r'''(['"])assets/''',r'\1/assets/',source)
for value,new in local_regex.items():
    source=re.sub(re.escape('/'+value+'/')+r'i?',lambda _: '/'+new+'/i',source)
source=replace(source,'<script src="/assets/commerce.js?v=20261030-welcome-ai"></script>','<script src="/en/commerce.js?v=full"></script>')
source=re.sub(r'<div id="phone-field"[^>]*>[\s\S]*?</div>', '<div id="email-field" hidden><label class="input-label" for="account-email">Email address</label><input class="question-input" id="account-email" name="email" type="email" autocomplete="email" maxlength="254" disabled><button class="text-btn" id="send-email-code" type="button">Send verification code</button><label class="input-label" for="email-code">Verification code</label><input class="question-input" id="email-code" name="email_code" inputmode="numeric" autocomplete="one-time-code" pattern="[0-9]{6}" maxlength="6" disabled></div>',source,count=1)
source=re.sub(r'<p class="report-note" id="account-help">[\s\S]*?</p>', '<p class="report-note" id="account-help">New accounts get one free AI reading and one free card-meaning reading. Use your username or verified email to sign in.</p>',source,count=1)
source=re.sub(r'<p class="demo-note"><strong>充值后[\s\S]*?</p>','<p class="demo-note">International checkout is being prepared. Your available readings and past orders are shown in your account.</p>',source,count=1)
source=source.replace('<div class="dialog-heading"><h2 id="plans-title">', '<div class="dialog-heading"><h2 id="plans-title">')
offer='<section id="subscription-preview" class="subscription-preview" aria-labelledby="subscription-preview-title"><h3 id="subscription-preview-title">Guanxin Plus</h3><p class="checkout-price">US$9.99 / month</p><ul><li>20 full AI readings each billing period</li><li>All 26 spreads included</li><li>Up to 3 follow-up questions per reading</li></ul><p class="report-note">Subscription checkout is being prepared. You will not be charged here.</p></section>'
source=replace(source, '<div id="plans-selection">', offer+'<div id="plans-selection" style="display:none">')
source=source.replace('<section id="checkout-panel"','<section id="checkout-panel" style="display:none"')
source=replace(source,'<h1>静下心，<br>让答案<em>慢慢浮现。</em></h1>','<h1>Take a breath.<br>Let the answer <em>come into focus.</em></h1>')
source=re.sub(r'<p class="lede">[\s\S]*?</p>','<p class="lede">Make space for the question on your mind.<br>Start with the cards, reflect on what they bring up, and decide what to do next.</p>',source,count=1)
source=source.replace('JSON.stringify(payload)','JSON.stringify(englishPayload(payload))').replace('JSON.stringify({question,theme})','JSON.stringify(englishPayload({question,theme}))')
source=replace(source,'const themes=',r'''function englishPayload(payload) {
  const themeCodes = { Relationships: "\u5173\u7cfb", Career: "\u4e8b\u4e1a", Self: "\u81ea\u6211", Other: "\u5176\u4ed6" };
  return { ...payload, ...(payload.theme ? {theme: themeCodes[payload.theme] || payload.theme} : {}), locale: "en" };
}
const themes=''')
source=rx.sub(translate,source)
source=source.replace('Start my free trial', 'Begin my reading').replace('26 Deck ·', '26 spreads ·')
source=source.replace('The Inner Observatory</small></div><div class="orbit"','GUANXIN TAROT</small></div><div class="orbit"')
commerce=(root/'assets/commerce.js').read_text(encoding='utf-8')
commerce=replace(commerce,'body: JSON.stringify(data)','body: JSON.stringify(englishPayload(data))')
commerce=re.sub(r"\$\('phone-field'\)\.hidden = !registration;\n[^\n]*\n[^\n]*", """$('email-field').hidden = !registration;
  for (const id of ['account-email', 'email-code']) {
    $(id).required = registration;
    $(id).disabled = !registration;
  }
  $('account-username').maxLength = registration ? 24 : 254;
  $('account-username').placeholder = registration ? '3–24 letters, numbers, hyphens or underscores' : 'Username or email';""",commerce,count=1)
commerce=re.sub(r"  \$\('account-phone'\)\.setCustomValidity\(''\);\n  if \(!registration\) [^\n]*\n",'',commerce,count=1)
commerce=replace(commerce,"$('account-phone').addEventListener('input', () => $('account-phone').setCustomValidity(''));","""$('send-email-code').addEventListener('click', async () => {
  const email = $('account-email');
  if (!email.reportValidity()) return;
  const button = $('send-email-code');
  button.disabled = true;
  $('auth-status').textContent = 'Sending a verification code…';
  try {
    const data = await commerceAPI('/api/account/email-code', { email: email.value, request_id: crypto.randomUUID() });
    $('auth-status').textContent = 'Check your inbox. The code expires in ten minutes.';
    $('email-code').focus();
    setTimeout(() => { button.disabled = false; }, data.retry_after * 1000);
  } catch (error) {
    $('auth-status').textContent = error.message;
    button.disabled = false;
  }
});""")
commerce=re.sub(r'  if \(registration\) \{\n    const mobile =[\s\S]*?\n  \}\n  const button','  const button',commerce,count=1)
commerce=replace(commerce,"'/api/account/register'","'/api/account/register-email'")
commerce=replace(commerce,"phone: $('account-phone').value,","email: $('account-email').value, email_code: $('email-code').value,")
commerce=replace(commerce,"$('account-phone').value = '';","$('account-email').value = ''; $('email-code').value = '';")
commerce=replace(commerce,"new URL('/', location.origin)","new URL('/en/', location.origin)")
commerce=replace(commerce,'https://tarot.ruichi0201.cn/?from=share','https://tarot.ruichi0201.cn/en/?from=share')
commerce=rx.sub(translate,commerce)
commerce=commerce.replace('My rights/orders', 'My readings and orders').replace('Start my free trial','Begin my reading').replace('26 Deck ·','26 spreads ·')
commerce=replace(commerce, "  $('checkout-panel').hidden = true; $('plans-selection').hidden = false; $('plans-status').textContent = '';", "  $('checkout-panel').hidden = true; $('plans-selection').hidden = true; $('plans-status').textContent = ''; $('subscription-preview').hidden = false;")
commerce=commerce.replace("'zh-CN', { timeZone: 'Asia/Shanghai' }", "'en', { timeZone: 'Asia/Shanghai' }")
commerce=commerce.replace("body.error ||", "englishError(body.error) ||").replace("data?.error ||", "englishError(data?.error) ||").replace("data.error ||", "englishError(data.error) ||")
messages={k:v for k,v in loc.items() if k.endswith(('。','！')) and len(k)<115}
prefix='const englishMessages = '+json.dumps(messages,ensure_ascii=False)+';\n'+r'''function englishError(message) {
  return typeof message==="string" && /[\u3400-\u9fff]/.test(message)
    ? englishMessages[message] || "The request could not be completed. Try again in a moment."
    : message;
}
'''
output=Path('en/full')
output.mkdir(exist_ok=True)
(output/'index.html').write_text(source,encoding='utf-8')
(output/'commerce.js').write_text(prefix+commerce,encoding='utf-8')
count=sum(1 for token in rx.finditer(source) if han.search(token[0]))
print('Untranslated HTML fragments:',count)

