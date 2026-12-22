const $=s=>document.querySelector(s);let state=null,stream=null,detectTimer=null,captureStudent=null,autoCaptureRunning=false;
const pageNames={overview:'Workspace / Dashboard',students:'Attendance / Student directory',live:'Attendance / Take attendance',reports:'Attendance / Session reports',guide:'Resources / Project guide'};
async function api(url,opts={}){const r=await fetch(url,{headers:{'Content-Type':'application/json'},...opts});let d;try{d=await r.json()}catch{d={}}if(!r.ok)throw Error(d.error||'Something went wrong');return d}
function toast(msg,error=false){const t=$('#toast');t.textContent=msg;t.className=error?'error':'';t.style.display='block';clearTimeout(toast.timer);toast.timer=setTimeout(()=>t.style.display='none',3500);$('#status').textContent=msg}
function esc(s){return String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function heading(k,t,s){return `<div class="eyebrow">${k}</div><h1>${t}</h1><p class="sub">${s}</p>`}
function btn(text,action,cls=''){return `<button class="btn ${cls}" data-action="${action}">${text}</button>`}
async function refresh(){state=await api('/api/state');$('#today').textContent=new Date().toLocaleDateString(undefined,{weekday:'short',day:'2-digit',month:'short',year:'numeric'});render(currentPage)}
let currentPage='overview';
function navigate(p){autoCaptureRunning=false;stopCamera();currentPage=p;document.querySelectorAll('.nav').forEach(b=>b.classList.toggle('active',b.dataset.page===p));$('#crumb').textContent=pageNames[p];$('#sidebar')?.classList.remove('open');render(p);window.scrollTo({top:0,behavior:'smooth'})}
function render(p){if(!state)return;let el=$('#page');
if(p==='overview'){let l=state.latest, rate=state.stats.rate==null?'—':state.stats.rate+'%';el.innerHTML=heading('YOUR CLASSROOM, AT A GLANCE','Good to see you.','A clear view of your roster, attendance sessions and recognition setup.')+`<div class="stats"><div class="card"><div class="statlabel">REGISTERED STUDENTS</div><div class="statvalue">${state.stats.total}</div><div class="statnote">Across your class roster</div></div><div class="card"><div class="statlabel">LATEST SESSION</div><div class="statvalue">${state.stats.present}</div><div class="statnote">Students marked present</div></div><div class="card"><div class="statlabel">ATTENDANCE RATE</div><div class="statvalue">${rate}</div><div class="statnote">Latest session coverage</div></div></div><div class="banner"><div><h2>Less roll call. More classroom.</h2><p>Start a session and record attendance with your webcam.</p></div>${btn('Start attendance →','goto-live','primary')}</div><div class="sectionhead"><h2>Latest session</h2><span class="muted">${l?esc(l.subject):'No sessions yet'}</span></div>${l?tableRows((l.roster||[]).map(s=>({Roll:s.roll,Name:s.name,Class:s.course,Status:l.marks[String(s.id)]?'Present':l.ended?'Absent':'Pending'})),['Roll','Name','Class','Status']):'<div class="card empty">No attendance sessions have been recorded yet.</div>'}`}
if(p==='students'){el.innerHTML=heading('ATTENDANCE / ROSTER','Students & face training','Register students, automatically collect face samples and train the recognition model without switching pages.')+`<div class="card" style="margin-bottom:18px"><div class="sectionhead"><h2>Add a student</h2><span class="muted">Roll numbers must be unique</span></div><form id="studentform"><div class="formrow"><div class="field"><label>Roll number</label><input name="roll" required maxlength="24" placeholder="e.g. BCA024"></div><div class="field"><label>Student name</label><input name="name" required maxlength="80" placeholder="Full name"></div><div class="field"><label>Class / course</label><input name="course" required maxlength="60" placeholder="e.g. BCA • Semester 3"></div></div><div class="formactions"><button class="btn primary">Register student</button></div></form></div><div class="split training-layout"><div class="card"><div class="sectionhead"><h2>Face sample camera</h2><span class="badge pending" id="trainingstatus">Camera off</span></div><div class="camera"><video id="video" autoplay playsinline></video><div class="scan-overlay" id="scanoverlay"><div class="scan-corners"></div><div class="scan-beam"></div><div class="face-guide"></div><div class="scan-label" id="scanlabel">AI FACE SCANNER · READY</div></div><div class="camhint" id="camhint"><span>◉</span>Camera preview appears here<br>Press Open camera, then Auto capture on a student</div></div><div class="formactions" style="margin-top:14px">${btn('Open camera','camera-on','primary')}${btn('Stop camera','camera-off')}${btn('Train model','train','dark')}</div><p class="muted" style="line-height:1.7;margin-top:12px">Automatic target: <b>15 clear samples per student</b>. Keep one face in frame, look toward the camera and slowly turn your head slightly during capture. Train the model on this same page.</p><div id="autoprogress" class="muted" aria-live="polite">Ready to capture samples.</div></div><div class="card"><div class="sectionhead"><h2>Student directory & samples</h2><span class="muted">${state.students.length} students</span></div><input id="studentsearch" placeholder="Search name or roll…" style="padding:10px 12px;border:1px solid var(--line);border-radius:7px;width:100%;margin-bottom:12px"><div id="studenttable">${studentsTable(state.students)}</div></div></div>`;loadSampleCounts()}
if(p==='live'){let courses=[...new Set(state.students.map(s=>s.course))];let active=state.active;el.innerHTML=heading('ATTENDANCE / LIVE SESSION','Take attendance','Start a class session, then use face recognition or record a manual entry.')+(active?`<div class="banner"><div><h2>Session in progress</h2><p>${esc(active.subject)} · ${esc(active.course)} · ${Object.keys(active.marks).length}/${active.roster.length} present</p></div>${btn('End session','end-session','primary')}</div>`:`<div class="card" style="margin-bottom:18px"><h2 style="margin-bottom:16px">New attendance session</h2><form id="sessionform"><div class="formrow"><div class="field"><label>Subject</label><input name="subject" value="Python Programming" required></div><div class="field"><label>Class / course</label><select name="course" required>${courses.map(c=>`<option>${esc(c)}</option>`).join('')}</select></div><div class="field" style="justify-content:end"><button class="btn primary">Start session</button></div></div></form>${!state.students.length?'<p class="muted">Register at least one student before starting.</p>':''}</div>`)+`<div class="split"><div class="card"><div class="sectionhead"><h2>Camera recognition</h2><span class="badge ${state.model_ready?'':'pending'}">${state.model_ready?'Model ready':'Model not trained'}</span></div><div class="camera"><video id="video" autoplay playsinline></video><div class="scan-overlay" id="scanoverlay"><div class="scan-corners"></div><div class="scan-beam"></div><div class="face-guide"></div><div class="scan-label" id="scanlabel">AI FACE SCANNER · READY</div></div><div class="camhint" id="camhint"><span>◉</span>Camera preview appears here<br>Allow browser camera access when prompted</div></div><div class="formactions" style="margin-top:14px">${btn('Open camera','camera-on','primary')}${btn('Stop camera','camera-off')}${btn('Train face model','train')}</div><p class="muted">Face recognition needs at least 15 clear face samples per student. Use student capture below to build the model.</p><div id="capturearea" class="field"><label>Capture samples for student</label><select id="capturewho"><option value="">Choose student…</option>${state.students.map(s=>`<option value="${s.id}">${esc(s.roll)} — ${esc(s.name)}</option>`).join('')}</select><div class="formactions">${btn('Capture one sample','capture-sample')}</div><span class="muted" id="samplecount">Select a student and open the camera.</span></div></div><div class="card"><h2 style="margin-bottom:14px">Session roster</h2>${active?tableRows(active.roster.map(s=>({Roll:s.roll,Name:s.name,Status:active.marks[String(s.id)]?'Present':active.ended?'Absent':'Pending',Action:active.marks[String(s.id)]?'—':`<button class="btn" data-mark="${s.id}">Mark present</button>`})),['Roll','Name','Status','Action']):'<div class="empty">Start a session to load the class roster.</div>'}</div></div>`}
if(p==='reports'){el.innerHTML=heading('ATTENDANCE / RECORDS','Session reports','Review saved sessions and export attendance as a CSV file.')+`<div class="sectionhead"><h2>Saved sessions (${state.sessions.length})</h2></div>`+(state.sessions.length?`<div class="tablewrap"><table><thead><tr><th>SUBJECT</th><th>CLASS</th><th>DATE</th><th>PRESENT</th><th>ROSTER</th><th>STATUS</th><th>ACTION</th></tr></thead><tbody>${[...state.sessions].reverse().map(s=>`<tr><td>${esc(s.subject)}</td><td>${esc(s.course)}</td><td>${esc((s.started||'').replace('T',' ').slice(0,16))}</td><td>${Object.keys(s.marks).length}</td><td>${s.roster.length}</td><td><span class="badge ${s.ended?'':'pending'}">${s.ended?'Completed':'In progress'}</span></td><td><button class="btn" data-report="${s.id}">View report</button> <a class="btn" href="/api/reports/${encodeURIComponent(s.id)}/csv">Export CSV</a></td></tr>`).join('')}</tbody></table></div><div id="reportdetail" style="margin-top:18px"></div>`:'<div class="card empty">No sessions saved yet. Take attendance to create your first report.</div>')}
if(p==='guide'){el.innerHTML=heading('RESOURCES / DOCUMENTATION','Project guide','How GEU works and how to set up the recognition workflow.')+`<div class="guidegrid"><div class="card"><h2>01 · Student directory</h2><p>Register each student with a unique roll number, name and class. Attendance sessions snapshot the selected class roster so old reports stay consistent.</p></div><div class="card"><h2>02 · Face samples</h2><p>Open the browser camera, select a student and capture clear face samples. Capture at least 15 samples per student under reasonable lighting before training.</p></div><div class="card"><h2>03 · Live attendance</h2><p>Start a session, allow camera access, train the model and use recognition to mark matched students. Manual marking remains available when recognition is not suitable.</p></div><div class="card"><h2>04 · Reports and privacy</h2><p>Attendance records and model files are stored in the local data folder on the computer running the server. CSV exports include status, time, method and notes. Obtain consent before collecting face data.</p></div><div class="card"><h2>Technology stack</h2><p>HTML, CSS and JavaScript frontend · Flask API · Python Store persistence · OpenCV Haar face detection and LBPH recognition · Pandas CSV export.</p></div><div class="card"><h2>Important note</h2><p>Browser camera access requires localhost or HTTPS and user permission. Face recognition is a best-effort aid, not proof of identity; confirm attendance and provide a manual alternative.</p></div></div>`}
}
function tableRows(rows,cols){if(!rows.length)return '<div class="empty">Nothing to show yet.</div>';return `<div class="tablewrap"><table><thead><tr>${cols.map(c=>`<th>${esc(c.toUpperCase())}</th>`).join('')}</tr></thead><tbody>${rows.map(r=>`<tr>${cols.map(c=>`<td>${c==='Status'?`<span class="badge ${r[c]==='Pending'?'pending':''}">${esc(r[c])}</span>`:c==='Action'?(r[c]||'—'):esc(r[c]??'—')}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`}
let sampleCounts={};
function studentsTable(students){if(!students.length)return '<div class="empty">Register your first student to get started.</div>';return `<div class="student-training-list">${students.map(s=>{let n=sampleCounts[String(s.id)]||0;return `<div class="student-training-row"><div class="student-training-info"><b>${esc(s.name)}</b><span>${esc(s.roll)} · ${esc(s.course)}</span><div class="samplebar"><span style="width:${Math.min(100,n/15*100)}%"></span></div><small>${n}/15 samples ${n>=15?'· Ready to train':'· More samples needed'}</small></div><button class="btn ${n>=15?'':'primary'}" data-auto-capture="${s.id}" ${autoCaptureRunning?'disabled':''}>${n>=15?'Capture more':'Auto capture'}</button></div>`}).join('')}</div>`}
async function loadSampleCounts(){try{let d=await api('/api/vision/counts');sampleCounts=d.counts||{};if($('#studenttable'))$('#studenttable').innerHTML=studentsTable(state.students)}catch{}}
async function autoCapture(sid){
 if(autoCaptureRunning)return;
 if(!stream)throw Error('Pehle “Open camera” dabao, phir Auto capture.');
 const v=$('#video');
 if(!v||!v.videoWidth||!v.videoHeight)throw Error('Camera abhi start ho raha hai. 1–2 second ruk kar dobara try karo.');
 autoCaptureRunning=true;captureStudent=String(sid);
 const student=state.students.find(s=>String(s.id)===captureStudent),progress=$('#autoprogress');
 const target=(sampleCounts[captureStudent]||0)>=15?(sampleCounts[captureStudent]||0)+5:15;
 const camera=v.closest('.camera');camera?.classList.add('scanning');
 const label=$('#scanlabel');if(label)label.textContent='AI SCANNING · FACE KO FRAME MEIN RAKHO';
 const button=document.querySelector(`[data-auto-capture="${captureStudent}"]`);if(button){button.disabled=true;button.textContent='Scanning…'}
 try{
  if(progress)progress.innerHTML=`<span class="live-dot"></span> <b>${esc(student?.name||'Student')}</b> ka face scan ho raha hai… <span id="capturenum">${sampleCounts[captureStudent]||0}/${target}</span>`;
  if($('#trainingstatus'))$('#trainingstatus').textContent='AI scanning…';
  let failures=0, consecutive=0;
  while(autoCaptureRunning&&(sampleCounts[captureStudent]||0)<target){
   await new Promise(r=>setTimeout(r,850));if(!autoCaptureRunning)break;
   try{
    const image=frame();
    const d=await api('/api/vision/capture/'+captureStudent,{method:'POST',body:JSON.stringify({image})});
    sampleCounts[captureStudent]=d.count;failures=0;consecutive++;
    if(progress)progress.innerHTML=`<span class="live-dot"></span> Face detected · sample saved automatically <b>${d.count}/${target}</b>`;
    if(label)label.textContent=`FACE LOCKED · ${d.count}/${target} SAMPLES`;
    if($('#studenttable'))$('#studenttable').innerHTML=studentsTable(state.students);
   }catch(err){
    failures++;if(label)label.textContent=err.message.toLowerCase().includes('face')?'SEARCHING FOR FACE…':'ANALYSING IMAGE…';
    if(progress)progress.textContent=`Scanning… ${err.message}. Face ko centre mein rakho aur lighting achhi rakho.`;
    if(failures>=30)throw Error('Face sample save nahi ho paaya. Camera permission, lighting aur face framing check karke dobara Auto capture dabao. Last issue: '+err.message);
   }
  }
  if((sampleCounts[captureStudent]||0)>=target){if(progress)progress.textContent=`Complete — ${student?.name}: ${sampleCounts[captureStudent]} samples saved.`;if(label)label.textContent='CAPTURE COMPLETE · READY TO TRAIN';toast(`Auto capture complete: ${student?.name} (${sampleCounts[captureStudent]} samples).`)}
 }finally{
  autoCaptureRunning=false;captureStudent=null;camera?.classList.remove('scanning');
  if($('#trainingstatus'))$('#trainingstatus').textContent=stream?'Camera on':'Camera off';
  if($('#studenttable'))$('#studenttable').innerHTML=studentsTable(state.students);
 }
}
async function startCamera(){
 if(stream){toast('Camera already on.');return}
 if(!navigator.mediaDevices?.getUserMedia)throw Error('Camera API unavailable. Open this site on localhost or HTTPS.');
 stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:'user',width:{ideal:1280},height:{ideal:720}},audio:false});
 const v=$('#video');if(!v)throw Error('Camera preview not found. Please reopen the Student directory page.');
 v.srcObject=stream;v.style.display='block';$('#camhint')?.classList.add('hidden');$('#camstatus').textContent='Camera on';
 await new Promise((resolve,reject)=>{if(v.readyState>=2&&v.videoWidth){resolve();return}const timer=setTimeout(()=>reject(Error('Camera started but video is not ready. Allow camera access and try again.')),8000);v.onloadedmetadata=()=>{clearTimeout(timer);resolve()}});
 await v.play();if(!v.videoWidth||!v.videoHeight)throw Error('Camera video is blank. Close other apps using the camera and try again.');
 if($('#scanlabel'))$('#scanlabel').textContent='AI SCANNER ACTIVE · LOOK AT CAMERA';
 if($('#trainingstatus'))$('#trainingstatus').textContent='Camera on · scanner active';
 if(detectTimer)clearInterval(detectTimer);
 detectTimer=setInterval(async()=>{if(!$('#video')||!stream||!v.videoWidth)return;try{const d=await api('/api/vision/detect',{method:'POST',body:JSON.stringify({image:frame()})});const n=d.faces?.length||0;if($('#scanlabel')&&!autoCaptureRunning)$('#scanlabel').textContent=n===1?'FACE DETECTED · READY TO CAPTURE':n>1?'MULTIPLE FACES · ONLY ONE PERSON':'SEARCHING FOR FACE…';const cam=v.closest('.camera');cam?.classList.toggle('face-found',n===1)}catch(err){if($('#autoprogress')&&!autoCaptureRunning)$('#autoprogress').textContent='Scanner connection issue: '+err.message}},1100);
 toast('Camera ready — select Auto capture beside a student.');
}
function frame(){let v=$('#video');if(!v||!v.videoWidth||!v.videoHeight)throw Error('Camera frame is not ready yet.');let c=document.createElement('canvas');c.width=v.videoWidth;c.height=v.videoHeight;c.getContext('2d').drawImage(v,0,0,c.width,c.height);return c.toDataURL('image/jpeg',.9)}
function stopCamera(){autoCaptureRunning=false;if(detectTimer)clearInterval(detectTimer);detectTimer=null;if(stream)stream.getTracks().forEach(t=>t.stop());stream=null;let v=$('#video');if(v){v.srcObject=null;v.style.display='none'}let h=$('#camhint');if(h)h.classList.remove('hidden');document.querySelectorAll('.camera').forEach(c=>c.classList.remove('scanning','face-found'));if($('#scanlabel'))$('#scanlabel').textContent='AI FACE SCANNER · READY';if($('#trainingstatus'))$('#trainingstatus').textContent='Camera off';$('#camstatus').textContent='Camera off'}
document.addEventListener('click',async e=>{const nav=e.target.closest('[data-page]');if(nav){navigate(nav.dataset.page);return}const mark=e.target.closest('[data-mark]');if(mark){try{await api('/api/session/mark',{method:'POST',body:JSON.stringify({student_id:Number(mark.dataset.mark),method:'Manual',note:'Manually marked by instructor'})});toast('Attendance marked.');await refresh()}catch(err){toast(err.message,true)}return}const report=e.target.closest('[data-report]');if(report){try{let d=await api('/api/reports/'+encodeURIComponent(report.dataset.report));$('#reportdetail').innerHTML='<div class="sectionhead"><h2>Attendance details</h2>'+`<a class="btn" href="/api/reports/${encodeURIComponent(report.dataset.report)}/csv">Export CSV</a></div>`+tableRows(d.rows,['Roll','Name','Class','Subject','Status','Time','Method','Note'])}catch(err){toast(err.message,true)}return}const cap=e.target.closest('[data-auto-capture]');if(cap){try{await autoCapture(cap.dataset.autoCapture)}catch(err){toast(err.message,true)}return}const a=e.target.closest('[data-action]')?.dataset.action;if(!a)return;try{if(a==='goto-live'){navigate('live')}else if(a==='camera-on'){await startCamera()}else if(a==='camera-off'){stopCamera();toast('Camera stopped.')}else if(a==='train'){await loadSampleCounts();let missing=state.students.filter(s=>(sampleCounts[String(s.id)]||0)<15);if(missing.length)throw Error('Need at least 15 samples for: '+missing.map(s=>s.name).join(', '));let d=await api('/api/vision/train',{method:'POST',body:'{}'});toast(`Model trained with ${d.samples} samples.`);await refresh()}else if(a==='end-session'){await api('/api/session/end',{method:'POST',body:'{}'});stopCamera();toast('Session ended and saved.');await refresh()} }catch(err){toast(err.message,true)}});
document.addEventListener('submit',async e=>{e.preventDefault();try{if(e.target.id==='studentform'){let d=Object.fromEntries(new FormData(e.target));await api('/api/students',{method:'POST',body:JSON.stringify(d)});toast('Student registered.');e.target.reset();await refresh()}else if(e.target.id==='sessionform'){let d=Object.fromEntries(new FormData(e.target));await api('/api/session/start',{method:'POST',body:JSON.stringify(d)});toast('Attendance session started.');await refresh()}}catch(err){toast(err.message,true)}});
document.addEventListener('input',e=>{if(e.target.id==='studentsearch'){let q=e.target.value.toLowerCase();$('#studenttable').innerHTML=studentsTable(state.students.filter(s=>(s.name+' '+s.roll+' '+s.course).toLowerCase().includes(q)))}});
$('#mobilemenu').addEventListener('click',()=>$('.sidebar').classList.toggle('open'));
document.addEventListener('keydown',e=>{if(e.key==='Escape')$('#sidebar')?.classList.remove('open')});
document.addEventListener('click',e=>{if(window.matchMedia('(max-width: 700px)').matches&&$('.sidebar')?.classList.contains('open')&&!e.target.closest('.sidebar')&&!e.target.closest('#mobilemenu'))$('.sidebar').classList.remove('open')});
setInterval(async()=>{if(currentPage==='live'&&stream&&state?.active){try{let d=await api('/api/vision/recognize',{method:'POST',body:JSON.stringify({image:frame()})});if(d.found?.some(x=>x.marked)){toast('Recognized and marked: '+d.found.filter(x=>x.marked).map(x=>x.name).join(', '));await refresh()}}catch{} }},3500);
refresh().catch(e=>toast(e.message,true));


// GEU Intelligent Assistant: calls the Flask server; the API key never reaches the browser.
function initAIAssistant(){
 const panel=document.querySelector('#ai-assistant');
 const launcher=document.querySelector('#ai-launcher');
 const close=document.querySelector('#ai-close');
 const form=document.querySelector('#ai-form');
 const input=document.querySelector('#ai-input');
 const messages=document.querySelector('#ai-messages');
 const send=document.querySelector('#ai-send');
 const status=document.querySelector('#ai-status');
 const liveDot=document.querySelector('.ai-live-dot');
 if(!panel||!launcher||!form||!input||!messages)return;
 const open=()=>{panel.classList.add('open');panel.setAttribute('aria-hidden','false');launcher.setAttribute('aria-expanded','true');setTimeout(()=>input.focus(),100)};
 const hide=()=>{panel.classList.remove('open');panel.setAttribute('aria-hidden','true');launcher.setAttribute('aria-expanded','false')};
 launcher.addEventListener('click',()=>panel.classList.contains('open')?hide():open());
 close?.addEventListener('click',hide);
 document.addEventListener('keydown',e=>{if(e.key==='Escape')hide()});
 function addMessage(text,kind='bot'){
  const node=document.createElement('div');
  node.className='ai-message '+(kind==='user'?'ai-user':kind==='error'?'ai-error':'ai-bot');
  node.textContent=text;
  messages.appendChild(node);
  messages.scrollTop=messages.scrollHeight;
  return node;
 }
 async function ask(question){
  const q=(question||'').trim();
  if(!q)return;
  addMessage(q,'user');
  input.value='';
  send.disabled=true;
  const pending=addMessage('Reviewing the attendance summary…');
  try{
   const response=await fetch('/api/assistant',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:q})});
   const data=await response.json();
   pending.remove();
   if(!response.ok)throw new Error(data.error||'The assistant could not answer right now.');
   addMessage(data.answer||'No answer was returned.');
  }catch(err){pending.remove();addMessage(err.message||'Connection error. Please try again.','error')}
  finally{send.disabled=false;input.focus()}
 }
 form.addEventListener('submit',e=>{e.preventDefault();ask(input.value)});
 document.querySelectorAll('[data-ai-prompt]').forEach(button=>button.addEventListener('click',()=>ask(button.dataset.aiPrompt)));
 fetch('/api/assistant/status').then(r=>r.json()).then(d=>{
  if(d.available){status.textContent='Connected · '+d.model;liveDot?.classList.add('ready')}
  else{status.textContent='Setup required · API key not configured';}
 }).catch(()=>{status.textContent='Assistant status unavailable'});
}
initAIAssistant();
