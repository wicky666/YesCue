// Assemble a portable offline story with the reviewed prototype and PNG.
import {readFileSync,writeFileSync} from 'node:fs';
const load=(file)=>readFileSync(new URL(file,import.meta.url));
const img=load('yescue-social.png').toString('base64');
const proto=load('../prototype/index.html').toString('base64');
const html=load('index.html').toString()
  .replace('href="yescue-social.png" target="_blank" rel="noopener"','href="data:image/png;base64,'+img+'" download="yescue-social.png"')
  .replace('href="../prototype/index.html"','href="#preview"')
  .replace('Open the image','Save the image').replace('查看分享图','保存分享图')
  .replace("connect-src 'none'", "frame-src 'self' data:; connect-src 'none'")
  .replace('</html>', '<dialog style="width:96vw;height:94vh;padding:12px;border:0;border-radius:12px"><button id="close" style="height:44px;padding:0 14px">← YesCue</button><iframe title="YesCue demo" sandbox="allow-scripts allow-downloads" style="display:block;width:100%;height:calc(100% - 44px);border:0"></iframe></dialog><script>const box=document.querySelector("dialog");document.getElementById("demo").onclick=e=>{e.preventDefault();box.querySelector("iframe").srcdoc=new TextDecoder().decode(Uint8Array.from(atob("'+proto+'"),ch=>ch.charCodeAt(0)));box.showModal()};document.getElementById("close").onclick=()=>box.close();box.onclose=()=>box.querySelector("iframe").srcdoc=""</script></html>');
writeFileSync(new URL('YesCue.html',import.meta.url),html);
