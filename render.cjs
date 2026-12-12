const {chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({channel:'chrome',chromiumSandbox:true});
 try {
 const page=await browser.newPage({serviceWorkers:'block'});
 await page.routeWebSocket('**/*',ws=>ws.close());
 const input=require('readline').createInterface({input:process.stdin})[Symbol.asyncIterator]();
 let chain=Promise.resolve(), n=0;
 await page.route('**/*',route=>{
  const r=route.request(), type=r.resourceType();
  if(++n>100 || r.method()!=='GET'||!['document','script','stylesheet','xhr','fetch'].includes(type)) return route.abort();
  chain=chain.then(async()=>{
   console.log(JSON.stringify({url:r.url()}));
   const {value}=await input.next();
   if(!value)return route.abort();
   const contentType=({script:'application/javascript',stylesheet:'text/css',document:'text/html'})[type]||'application/json';
   await route.fulfill({body:Buffer.from(value,'base64'),contentType});
  }).catch(()=>{});
  return chain;
 });
 await page.goto(process.argv[2],{waitUntil:'domcontentloaded',timeout:90000});
 for(let i=0;i<8;i++){await page.mouse.wheel(0,1000);await page.waitForTimeout(350)}
 await chain;
 const html=await page.evaluate(()=>{
  for(const el of document.querySelectorAll('body *')){
   const bg=getComputedStyle(el).backgroundImage;
   if(bg.includes('url(')) el.style.backgroundImage=bg;
  }
  return document.documentElement.outerHTML;
 });
 console.log(JSON.stringify({html}));
 }finally{await browser.close();process.exitCode=0;process.stdin.destroy()}
})().catch(e=>{console.error(e);process.exit(1)});
