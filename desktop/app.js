const $=s=>document.querySelector(s);const $$=s=>[...document.querySelectorAll(s)];
const state={base:sessionStorage.getItem("jarvisBase")||"http://127.0.0.1:8765",token:sessionStorage.getItem("jarvisToken")||"",tasks:[],health:null};
let installPrompt=null;
const installButton=$("#install-app");
window.addEventListener("beforeinstallprompt",event=>{
  event.preventDefault();
  installPrompt=event;
  installButton.hidden=false;
});
window.addEventListener("appinstalled",()=>{
  installPrompt=null;
  installButton.hidden=true;
});
installButton.addEventListener("click",async()=>{
  if(!installPrompt)return;
  installButton.disabled=true;
  try{
    await installPrompt.prompt();
    await installPrompt.userChoice;
    installPrompt=null;
    installButton.hidden=true;
  }finally{
    installButton.disabled=false;
  }
});
const $unusedInstallGuard=()=>{};
function setNotice(id,message,error=false){const el=$(id);el.textContent=message;el.style.color=error?"#f49a9a":"#79d8ae"}
function api(path,options={}){if(!state.token)throw new Error("Add your local control token in Settings first.");return fetch(state.base.replace(/\/$/,"")+path,{...options,headers:{"Authorization":"Bearer "+state.token,"Content-Type":"application/json",...(options.headers||{})}}).then(async r=>{const data=await r.json().catch(()=>({error:"Invalid server response"}));if(!r.ok)throw new Error(data.error||"Request failed ("+r.status+")");return data})}
function go(view){$$(".page").forEach(p=>p.classList.toggle("hidden",p.id!=="view-"+view));$$(".nav-item").forEach(b=>b.classList.toggle("active",b.dataset.view===view));$("#page-crumb").textContent=view.toUpperCase();if(view==="tasks")renderTasks("#all-tasks");if(view==="activity")renderTasks("#activity-list")}
$$("[data-view]").forEach(b=>b.addEventListener("click",()=>go(b.dataset.view)));
function statusClass(s){return ["queued","leased","completed","failed"].includes(s)?s:""}
function taskMarkup(t){const d=new Date((t.created_at||0)*1000);return '<div class="task-row"><div><div class="task-title">'+escapeHtml(t.title)+'</div><div class="task-meta">'+escapeHtml(t.task_id||"")+' · '+(d.toLocaleString())+'</div></div><span class="status '+statusClass(t.status)+'">'+escapeHtml(t.status)+'</span><span class="task-meta">'+Number(t.attempts||0)+' attempt(s)</span></div>'}
function escapeHtml(v){return String(v).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
function renderTasks(target){const el=$(target);if(!state.tasks.length){el.innerHTML='<div class="empty">No tasks yet. Queue your first assignment above.</div>';return}el.innerHTML=state.tasks.slice().reverse().map(taskMarkup).join("")}
function updateStats(){const counts={queued:0,leased:0,completed:0,failed:0};state.tasks.forEach(t=>{if(counts[t.status]!==undefined)counts[t.status]++});$("#stat-queued").textContent=counts.queued;$("#stat-running").textContent=counts.leased;$("#stat-completed").textContent=counts.completed;$("#stat-failed").textContent=counts.failed;renderTasks("#recent-tasks");renderTasks("#all-tasks");renderTasks("#activity-list")}
async function refresh(){if(!state.token)return;try{const [health,tasks]=await Promise.all([api("/v1/health"),api("/v1/tasks?limit=100")]);state.health=health;state.tasks=tasks.tasks||[];$("#connection-dot").classList.add("online");$("#connection-label").textContent="Connected";$("#api-state").textContent="ONLINE";$("#queue-state").textContent="READY";$("#worker-state").textContent="UNKNOWN";updateStats();return true}catch(e){$("#connection-dot").classList.remove("online");$("#connection-label").textContent="Disconnected";$("#api-state").textContent="OFFLINE";$("#queue-state").textContent="—";$("#worker-state").textContent="UNKNOWN";setNotice("#task-notice",e.message,true);return false}}
$("#task-form").addEventListener("submit",async e=>{e.preventDefault();const title=$("#task-title").value.trim();if(!title)return;const button=e.submitter;button.disabled=true;try{await api("/v1/tasks",{method:"POST",body:JSON.stringify({title})});$("#task-title").value="";setNotice("#task-notice","Task added to Jarvis's queue.");await refresh()}catch(err){setNotice("#task-notice",err.message,true)}finally{button.disabled=false}});
$("#settings-form").addEventListener("submit",async e=>{e.preventDefault();state.base=$("#api-url").value.trim();state.token=$("#api-token").value.trim();sessionStorage.setItem("jarvisBase",state.base);sessionStorage.setItem("jarvisToken",state.token);try{const connected=await refresh();if(!connected){setNotice("#settings-notice","Could not connect. Check the token and make sure Jarvis Desktop is running.",true);return}setNotice("#settings-notice","Connection saved for this browser session.");go("overview")}catch(err){setNotice("#settings-notice",err.message,true)}});
$("#new-task-button").addEventListener("click",()=>{go("overview");$("#task-title").focus()});$("#refresh-activity").addEventListener("click",refresh);
$("#api-url").value=state.base;$("#api-token").value=state.token;
if("serviceWorker"in navigator)window.addEventListener("load",()=>navigator.serviceWorker.register("/sw.js").catch(()=>{}));
async function bootstrap(){
  $("#api-url").value=location.origin;
  try{
    const response=await fetch("/app-config",{cache:"no-store"});
    if(!response.ok)throw new Error("Local app configuration is unavailable.");
    const config=await response.json();
    if(typeof config.token!=="string"||config.token.length<32)throw new Error("Invalid local app configuration.");
    state.base=location.origin;state.token=config.token;
    sessionStorage.setItem("jarvisBase",state.base);sessionStorage.setItem("jarvisToken",state.token);
    $("#api-token").value=state.token;
    const connected=await refresh();
    if(!connected)throw new Error("Jarvis local service did not respond.");
  }catch(error){
    if(state.token&&await refresh())return;
    setNotice("#task-notice","Jarvis is not connected. Start Jarvis Desktop and reload this page.",true);
    $("#recent-tasks").innerHTML='<div class="empty">Start Jarvis Desktop from your app launcher, then reload this page.</div>';
  }
}
bootstrap();
setInterval(refresh,5000);
