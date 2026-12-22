/* Dependency-free Markdown renderer. Escapes text and allows only http(s) links. */
(function(){
"use strict";
const esc=s=>String(s).replace(/[&<>\"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'\"':"&quot;","'":"&#39;"}[c]));
function inline(s){let t=esc(s),codes=[];
t=t.replace(/\x60([^\x60\n]+)\x60/g,(_,v)=>{const k="@@C"+codes.length+"@@";codes.push("<code>"+v+"</code>");return k;});
t=t.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g,(_,label,url)=>'<a href="'+url+'" target="_blank" rel="noopener noreferrer">'+label+'</a>');
t=t.replace(/\*\*([^*\n]+)\*\*/g,"<strong>$1</strong>").replace(/__([^_\n]+)__/g,"<strong>$1</strong>");
t=t.replace(/(^|[^*])\*([^*\n]+)\*/g,"$1<em>$2</em>").replace(/(^|[^_])_([^_\n]+)_/g,"$1<em>$2</em>");
return t.replace(/@@C(\d+)@@/g,(_,i)=>codes[Number(i)]);}
function render(source){const lines=String(source==null?"":source).replace(/\r\n?/g,"\n").split("\n"),out=[];let para=[],list=null,quote=[],fence=false,code=[];
const fp=()=>{if(para.length){out.push("<p>"+inline(para.join(" "))+"</p>");para=[];}};
const fl=()=>{if(list){out.push("<"+list.type+">"+list.items.map(x=>"<li>"+inline(x)+"</li>").join("")+"</"+list.type+">");list=null;}};
const fq=()=>{if(quote.length){out.push("<blockquote><p>"+quote.map(inline).join("<br>")+"</p></blockquote>");quote=[];}};
const flush=()=>{fp();fl();fq();};
for(let i=0;i<lines.length;i++){const line=lines[i];
if(fence){if(/^\s*```/.test(line)){out.push("<pre><code>"+esc(code.join("\n"))+"</code></pre>");fence=false;code=[];}else code.push(line);continue;}
if(/^\s*```/.test(line)){flush();fence=true;code=[];continue;}
if(!line.trim()){flush();continue;}
const h=line.match(/^\s{0,3}(#{1,3})\s+(.+?)\s*#*\s*$/);if(h){flush();const n=h[1].length;out.push("<h"+n+">"+inline(h[2])+"</h"+n+">");continue;}
if(/^\s{0,3}([-*_])(?:\s*\1){2,}\s*$/.test(line)){flush();out.push("<hr>");continue;}
const q=line.match(/^\s{0,3}>\s?(.*)$/);if(q){fp();fl();quote.push(q[1]);continue;}fq();
if(line.includes("|")&&i+1<lines.length&&/^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$/.test(lines[i+1])){
flush();
const cells=value=>value.trim().replace(/^\|/,"").replace(/\|$/,"").split("|").map(x=>x.trim());
const heads=cells(line),rows=[];i++;
while(i+1<lines.length&&lines[i+1].includes("|")&&lines[i+1].trim()){i++;rows.push(cells(lines[i]));}
out.push("<table><thead><tr>"+heads.map(x=>"<th>"+inline(x)+"</th>").join("")+"</tr></thead><tbody>"+rows.map(row=>"<tr>"+heads.map((_,n)=>"<td>"+inline(row[n]||"")+"</td>").join("")+"</tr>").join("")+"</tbody></table>");
continue;
}
const item=line.match(/^\s*(?:[-*+]|\d+[.)])\s+(.+)$/);if(item){fp();const type=/^\s*\d/.test(line)?"ol":"ul";if(list&&list.type!==type)fl();if(!list)list={type,items:[]};list.items.push(item[1]);continue;}
fl();para.push(line.trim());}
if(fence)out.push("<pre><code>"+esc(code.join("\n"))+"</code></pre>");flush();return out.join("");}
window.renderJarvisMarkdown=render;
})();