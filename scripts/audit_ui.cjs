/* Geometry, typography and contrast checks against synthetic rendered screens. */
const {chromium} = require(process.env.PLAYWRIGHT_PACKAGE || 'playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');

function inspectScreen() {
  const issues = [];
  const shown = el => el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden' && !el.closest('[hidden],.sr-only');
  const rect = el => el.getBoundingClientRect();
  const inside = (a,b) => a.left >= b.left-2 && a.right <= b.right+2 && a.top >= b.top-2 && a.bottom <= b.bottom+2;
  const rgb = value => (value.match(/[\d.]+/g) || []).map(Number);
  const luminance = c => c.slice(0,3).map(n => n/255).map(n => n <= .04045 ? n/12.92 : ((n+.055)/1.055)**2.4).reduce((s,n,i) => s+n*[.2126,.7152,.0722][i],0);
  const background = el => {
    const chain=[];
    for (let node=el; node; node=node.parentElement) chain.unshift(node);
    let color=[255,255,255];
    for (const node of chain) {
      const c=rgb(getComputedStyle(node).backgroundColor), alpha=c[3] ?? 1;
      if(c.length>=3) color=color.map((n,i)=>n*(1-alpha)+c[i]*alpha);
    }
    return color;
  };
  const checkContrast = (el, text, color) => {
    if(el.closest('.login-visual,[disabled],[aria-disabled=true]')) return;
    const style=getComputedStyle(el), fg=rgb(color || style.color), bg=background(el);
    if(fg.length<3) return;
    const l1=luminance(fg),l2=luminance(bg), ratio=(Math.max(l1,l2)+.05)/(Math.min(l1,l2)+.05);
    const size=parseFloat(style.fontSize), large=size>=24 || (size>=18.66 && +style.fontWeight>=600);
    if(ratio < (large?3:4.5)-.02) issues.push({kind:'contrast',text:text.trim().slice(0,75),ratio:+ratio.toFixed(2),fg:color || style.color,bg});
  };
  for(const el of document.querySelectorAll('.global-search,.search-field')) {
    if(!shown(el)) continue;
    const input=el.querySelector('input'), icon=el.querySelector('svg');
    if(input && icon && rect(icon).right+4>rect(input).left) issues.push({kind:'search-overlap',text:input.placeholder});
    if(input && rect(input).width<100) issues.push({kind:'search-too-narrow',width:rect(input).width});
  }
  for(const el of document.querySelectorAll('button,.button,.text-link,.back-link,.top-icon')) {
    if(!shown(el)) continue;
    for(const icon of el.querySelectorAll('svg')) if(!inside(rect(icon),rect(el))) issues.push({kind:'icon-outside',text:el.textContent.trim().slice(0,50)});
    const walker=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);
    for(let node; (node=walker.nextNode());) {
      if(!node.textContent.trim() || !shown(node.parentElement)) continue;
      const range=document.createRange();range.selectNodeContents(node);
      for(const r of range.getClientRects()) if(!inside(r,rect(el))) issues.push({kind:'button-text-outside',text:node.textContent.trim().slice(0,50)});
    }
  }
  const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
  for(let node; (node=walker.nextNode());) {
    const el=node.parentElement;
    if(!node.textContent.trim() || !shown(el) || el.closest('script,style,svg,option,.skip-link')) continue;
    checkContrast(el,node.textContent);
  }
  for(const el of document.querySelectorAll('input:not([type=hidden]),textarea')) {
    if(!shown(el)) continue;
    if(el.type === 'time') {
      const style=getComputedStyle(el);
      const textWidth=el.clientWidth-parseFloat(style.paddingLeft)-parseFloat(style.paddingRight);
      if(textWidth<96) issues.push({kind:'time-field-too-narrow',width:textWidth});
    }
    if(el.value) checkContrast(el,el.value);
    else if(el.placeholder) checkContrast(el,el.placeholder,getComputedStyle(el,'::placeholder').color);
  }
  return issues;
}

(async()=>{
  const root=path.resolve('outputs/ui-review');
  const server=http.createServer((req,res)=>{
    const file=path.resolve(root,'.'+new URL(req.url,'http://localhost').pathname);
    if(!file.startsWith(root+path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) return res.writeHead(404).end();
    const types={'.html':'text/html; charset=utf-8','.css':'text/css','.js':'text/javascript','.woff2':'font/woff2','.png':'image/png','.json':'application/json'};
    res.setHeader('Content-Type',types[path.extname(file)] || 'application/octet-stream');fs.createReadStream(file).pipe(res);
  });
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  const browser=await chromium.launch({executablePath:process.env.UI_BROWSER || 'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});
  const samples=fs.readdirSync(root).filter(n=>n.endsWith('.html'));
  const report=[];
  try {
    for(const width of [360,390,768,1024,1440]) {
      const page=await browser.newPage({viewport:{width,height:960},locale:'es-PE'});
      for(const sample of samples) {
        await page.goto(`http://127.0.0.1:${server.address().port}/${sample}`);
        await page.evaluate(()=>document.fonts.ready);
        assert.equal(await page.evaluate(()=>document.fonts.check('600 16px "IBM Plex Sans"')),true,`${sample}: missing IBM Plex`);
        assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true,`${sample}: overflow ${width}`);
        let issues=await page.evaluate(inspectScreen);
        const heading=await page.locator('.page-head h1,.login-box h2').first().evaluateAll(els=>els.map(el=>+getComputedStyle(el).fontWeight));
        if(heading.some(n=>n<600)) issues.push({kind:'heading-weight'});
        if(issues.length) report.push({sample,width,issues});
        if([390,1440].includes(width) && ['dashboard.html','clinical-form.html','histories.html','login.html','patient-form.html','documents-optical.html','technical-dashboard.html','whatsapp-connected.html'].includes(sample)) {
          await page.screenshot({path:path.join(root,`audit-${sample.replace('.html','')}-${width}.png`),fullPage:true});
          if(sample === 'clinical-form.html') {
            await page.screenshot({path:path.join(root,`proposal-consultation-${width}.png`)});
            await page.locator('#consulta').screenshot({path:path.join(root,`proposal-examination-${width}.png`)});
          }
        }
      }
      await page.close();
      console.log(`Visibility audit ${width}px: ${samples.length} screens.`);
    }
    const page=await browser.newPage({viewport:{width:1440,height:960}});
    for(const [sample,selector] of [['dashboard','.week-day.selected'],['dashboard','.button.primary'],['dashboard','.button.secondary'],['dashboard','.sidebar a.active'],['histories','.text-link']]) {
      await page.goto(`http://127.0.0.1:${server.address().port}/${sample}.html`);
      const el=page.locator(selector).first();
      if(!await el.count()) continue;
      await el.hover();
      await page.waitForTimeout(180);
      const issues=(await page.evaluate(inspectScreen)).filter(i=>i.kind==='contrast');
      if(issues.length) report.push({sample,selector,state:'hover',issues});
    }
    await page.goto(`http://127.0.0.1:${server.address().port}/appointment-form.html`);
    await page.getByRole('button',{name:'Elegir hora: Hora de la cita',exact:true}).click();
    await page.locator('[data-hour="9"]').click();
    await page.locator('[data-hour="9"]').hover();
    await page.waitForTimeout(180);
    const dialogIssues=await page.evaluate(inspectScreen);
    if(dialogIssues.length) report.push({sample:'time-dialog',state:'hover',issues:dialogIssues});
    await page.screenshot({path:path.join(root,'audit-time-hover-1440.png')});
    await page.close();
    fs.writeFileSync(path.join(root,'visibility-report.json'),JSON.stringify(report,null,2));
    console.log(`Audit issues: ${report.reduce((n,r)=>n+r.issues.length,0)}. Details: outputs/ui-review/visibility-report.json`);
    assert.equal(report.length,0,'Visibility/contrast issues remain; inspect the JSON report.');
  } finally {
    await browser.close();await new Promise(resolve=>server.close(resolve));
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
