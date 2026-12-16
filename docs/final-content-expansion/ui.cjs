// Only authenticated document reads reach the demo. Learning requests go to TestClient.
const fs=require('fs'),assert=require('node:assert/strict'),crypto=require('node:crypto')
const {chromium}=require(process.env.APPDATA+'/npm/node_modules/@playwright/cli/node_modules/playwright')
const root='docs/final-content-expansion/', records=[]
const py=require('child_process').spawn('lms-dlu-demo/venv/Scripts/python.exe',['-B','-X','utf8','docs/final-quality-enhancement/checks/fixture.py'],{windowsHide:true,stdio:['pipe','pipe','inherit']})
const pending=[]
require('readline').createInterface({input:py.stdout}).on('line',line=>{if(line.startsWith('@@'))pending.shift()(JSON.parse(line.slice(2)))})
const send=args=>new Promise(resolve=>{pending.push(resolve);py.stdin.write(JSON.stringify(args)+'\n')})
const save=()=>fs.writeFileSync(root+'browser.json',JSON.stringify(records,null,2)+'\n')
;(async()=>{
const browser=await chromium.launch({channel:'chrome',headless:true})
try{
for(const who of ['A','B']){
 const course=who==='A'?'INT1339':'INT2001'
 const ctx=await browser.newContext({viewport:{width:1440,height:1000},locale:'vi-VN',reducedMotion:'reduce'})
 const p=await ctx.newPage()
 p.setDefaultTimeout(10000)
 let docs=[],quiz,profile,plan,deck,chat,review
 await ctx.route('**/api/backend/**',async route=>{
  const req=route.request(),method=req.method(),url=decodeURIComponent(new URL(req.url()).pathname.slice('/api/backend'.length))
  if(method==='GET'&&(url==='/auth/me'||url.endsWith('/documents')||url.endsWith('/file')))return route.continue()
  if(!url.startsWith('/learning/'))return route.abort()
  const [status,body]=await send([who,method,url,req.postData()?req.postDataJSON():null])
  if(status!==200) console.log('HTTP',status,url.split('/').pop(),body.detail?.code)
  if(url.endsWith('/quizzes'))quiz=body
  if(url.endsWith('/agent/profile'))profile=body
  if(url.endsWith('/plan'))plan=body.plan||body
  if(url.endsWith('/evaluate'))plan=body
  if(url.endsWith('/flashcard-decks'))deck=body
  if(url.endsWith('/chat'))chat=body
  if(url.endsWith('/review'))review=body
  await route.fulfill({status,json:body})
 })
 const wait=suffix=>p.waitForResponse(r=>r.url().endsWith(suffix),{timeout:16000})
 const click=async name=>p.getByRole('button',{name,exact:true}).first().click()
 const nav=async label=>p.locator('nav button').filter({hasText:label}).first().click()
 const doc=wait('/'+course+'/documents'), prof=wait('/agent/profile')
 await p.goto('http://127.0.0.1:3001/')
 await p.getByRole('button').filter({hasText:'Sinh viên '+who}).click()
 docs=(await (await doc).json()).publications
 await prof
 assert.equal(docs.length,3)
 const chapter=n=>docs.find(x=>x.filename.startsWith(who==='A'?'Chuong '+n:'S0'+n+'_'))
 const pdf=async (button,d,page)=>{
  const response=wait('/file'),tab=ctx.waitForEvent('page',{timeout:12000})
  await button.click()
  const file=await response,popup=await tab
  assert.equal(file.status(),200)
  assert.equal(crypto.createHash('sha256').update(await file.body()).digest('hex'),d.source_sha256)
  await popup.waitForURL(u=>u.hash==='#page='+page,{waitUntil:'commit',timeout:12000})
  await popup.close()
  records.push({who,opened:d.filename,page,sha256:d.source_sha256})
 }
 const samples=['Tạm dừng','Kiểm tra chuỗi','Chuỗi điều kiện','Các lớp Clean Architecture','Mã phản hồi','Ánh xạ HTTP']
 for(const i of who==='A'?[1,2,3]:[4,5,6]){
  const d=chapter(i>3?i-2:i), topic=samples[i-1]
  console.log(who,i,topic)
  await nav('Luyện tập')
  await p.locator('#quiz-document').selectOption(d.document_id)
  await p.locator('#quiz-topic').fill(topic)
  await p.locator('#difficulty').selectOption('easy')
  await p.locator('#quiz-count').fill('5')
  const start=wait('/quizzes')
  await click('Tạo bài luyện tập');await start
  assert.equal(quiz.assessment_mode,'practice')
  assert.equal(quiz.questions.length,1)
  const q=quiz.questions[0]
  assert.equal(q.question_id,'DT-'+course+'-0'+i+'-0'+[18,17,16,17,16,16][i-1])
  assert(!JSON.stringify(quiz.questions).match(/correct_option|answer_key|explanation/))
  await p.locator('fieldset.question-card label').first().click()
  const refresh=wait('/agent/profile')
  await click('Nộp bài');await refresh
  await click('Xem giải thích')
  await p.locator('.explanation').first().waitFor()
  assert.equal(review.results[0].question,q.question)
  assert.equal(profile.overall_mastery,null)
  const r=review.results[0]
  assert(r.explanation && (await p.locator('.result').innerText()).includes(r.explanation.slice(0,24)))
  await p.locator('.result').screenshot({path:root+i+'-review.png'})
  await pdf(p.locator('.explanation-source').first(),d,r.sources[0].page)
  await nav('Thẻ ôn tập')
  await p.locator('#flashcard-document').selectOption(d.document_id)
  await p.locator('#flashcard-topic').fill(topic)
  await p.locator('#flashcard-difficulty').selectOption('easy')
  await p.locator('#flashcard-count').fill('5')
  const opened=wait('/flashcard-decks')
  await click('Bắt đầu ôn tập');await opened
  assert.equal(deck.flashcards.length,1)
  const card=deck.flashcards[0]
  assert.equal(card.curated_card_id,'DT-FC-'+course+'-0'+i+'-0'+[21,22,22,22,21,22][i-1])
  assert.equal(card.source.document_id,d.document_id)
  await p.locator('button.flashcard').click()
  await p.locator('.ratings').waitFor()
  await p.locator('.flashcard-panel').screenshot({path:root+i+'-deck.png'})
  await pdf(p.locator('.flashcard-source').first(),d,card.source.pdf_page)
  const rated=wait('/reviews'),label=['Chưa nhớ','Khó nhớ','Nhớ tốt','Rất dễ'][(i-1)%4]
  await click(label);assert.equal((await rated).status(),200)
  records.push({who,topic,quiz:q.question_id,card:card.curated_card_id,label,mastery:profile.overall_mastery})
  save()
 }
 await ctx.close()
}
records.push((await send([]))[1]);save()
}finally{await browser.close();py.kill()}
})().catch(e=>{console.error(e.stack.slice(0,620));py.kill();process.exitCode=1})
