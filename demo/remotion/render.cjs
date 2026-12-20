const {bundle}=require('@remotion/bundler');
const {selectComposition,renderStill,renderMedia,openBrowser}=require('@remotion/renderer');
const path=require('path');
const browserExecutable=process.env.CHROME_PATH||'C:/Users/HLC/AppData/Local/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-win64/chrome-headless-shell.exe';
(async()=>{
 const serveUrl=await bundle({entryPoint:path.resolve('src/index.tsx'),publicDir:path.resolve('public')});
 const browser=await openBrowser('chrome',{browserExecutable});
 try{
  const composition=await selectComposition({serveUrl,id:'AlertCoachDemo',puppeteerInstance:browser});
  const timeline=require('./src/timeline.json');
  if(process.argv.includes('--qa')){
   for(let i=0;i<timeline.length;i++){
    const s=timeline[i];const p=s.id==='webhook'?.91:s.id==='stats'?.80:s.id==='trigger'?.31:.65;
    await renderStill({serveUrl,composition,puppeteerInstance:browser,output:path.resolve('../qa',String(i+1).padStart(2,'0')+'-'+s.id+'.png'),frame:s.start+Math.floor(s.frames*p)});
    console.log('QA '+s.id);
   }
  }else{
   let last=-1;
   await renderMedia({serveUrl,composition,puppeteerInstance:browser,outputLocation:path.resolve('../AlertCoach-demo.mp4'),codec:'h264',crf:18,pixelFormat:'yuv420p',audioCodec:'aac',audioBitrate:'192k',concurrency:2,onProgress:({progress})=>{const pct=Math.floor(progress*100);if(pct>=last+5){last=pct;console.log('Render '+pct+'%')}}});
  }
 }finally{await browser.close({silent:true});}
})().catch(e=>{console.error(e);process.exit(1)});
