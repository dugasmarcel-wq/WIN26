"""Connect exact 1.13 frontend to the enhanced native bridge."""
from pathlib import Path
import sys
assets=Path(sys.argv[1])
def change(file,old,new):
    p=assets/file;s=p.read_text()
    if s.count(old)!=1:raise ValueError(f"Unexpected {file}: {old[:100]}")
    p.write_text(s.replace(old,new,1))
change("app.js",'''data-seconds="'+g.seconds+'"''','''data-seconds="'+g.seconds+'" data-target="'+g.target+'"''')
change("app.js","' / 60m'+(g.seconds>3600?' · +'+timeLabel(g.seconds-3600):'')","' / '+timeLabel(g.target)+(g.seconds>g.target?' · +'+timeLabel(g.seconds-g.target):'')")
change("app.js","(state.timer?.goal===g.id?' · Running':'')","(state.timer?.goal===g.id?(state.timer.paused?' · Paused':' · Running'):'')")
change("app.js","setting('App updates','Daybook '+esc(state.version),'Check now','updates')+","")
change("app.js","['updates','check'],","")
change("method.js","Math.min(100,Number(el.dataset.seconds)/36)","(Number(el.dataset.target)>0?Math.min(100,100*Number(el.dataset.seconds)/Number(el.dataset.target)):0)")
change("method.js","done=rows.filter(g=>g.seconds>=3600).length","target=rows.reduce((n,g)=>n+g.target,0),applicable=rows.filter(g=>g.target>0),done=applicable.filter(g=>g.seconds>=g.target).length")
change("method.js","timeLabel(seconds)+' / 4h · '+done+'/4'","timeLabel(seconds)+' / '+timeLabel(target)+' · '+done+'/'+applicable.length")
change("method.js","const day=state.today,running=state.timer||{},own=running.goal===id;","const day=state.today,running=api('state').timer||{},own=running.goal===id,observed=Date.now();")
change("method.js","'</b> / 60 min'+(g.seconds>3600?' · '+esc(timeLabel(g.seconds-3600))+' extra':'')","'</b> / '+esc(timeLabel(g.target))+(g.seconds>g.target?' · '+esc(timeLabel(g.seconds-g.target))+' extra':'')")
change("method.js","(own?'Stop and save':'Start')","(own?(running.paused?'Resume':'Pause'):'Start')")
change("method.js","(own?'<button type=\"button\" id=\"discardTimer\">Discard</button>':'')","(own?'<button type=\"button\" id=\"finishTimer\">Finish</button><button type=\"button\" id=\"discardTimer\">Discard</button>':'')")
change("method.js","if(own)api('methodStop',{id});else api('methodStart',{id,day});dialog.close();render();","if(own)api(running.paused?'methodResume':'methodPause',{id});else api('methodStart',{id,day});dialog.close();render();timeEntry(id);")
change("method.js","if(own){\n   $('#discardTimer')","if(own){\n   $('#finishTimer').onclick=()=>{api('methodStop',{id});dialog.close();render();};\n   $('#discardTimer')")
change("method.js","Math.floor((Date.now()-running.started)/1000)","Math.floor((running.elapsedMillis+(running.paused?0:Date.now()-observed))/1000)")
change("modules.js","const current=moduleDay===state.today,seconds=current?g.seconds:(api('dayGoals',{day:moduleDay}).find(x=>x.id===g.id)?.seconds||0);","const current=moduleDay===state.today,record=current?g:api('dayGoals',{day:moduleDay}).find(x=>x.id===g.id),seconds=record?.seconds||0,target=record?.target||0;")
change("modules.js","' / 60m</b><progress max=\"3600\" value=\"'+Math.min(seconds,3600)","' / '+esc(timeLabel(target))+'</b><progress max=\"'+Math.max(1,target)+'\" value=\"'+Math.min(seconds,target)")
change("journal-ui.js","r.timed?Math.min(1,(r.seconds||0)/3600)","r.timed?(r.target>0?Math.min(1,(r.seconds||0)/r.target):null)")
change("journal-ui.js","g?.timed?Math.min(1,(g.seconds||0)/3600)","g?.timed?(g.target>0?Math.min(1,(g.seconds||0)/g.target):null)")
change("journal-ui.js","timeLabel(g.seconds):v===null","timeLabel(g.seconds)+' / '+timeLabel(g.target):v===null")
change("journal-ui.js","timeLabel(total)+' / 4h'","timeLabel(total)+' / '+timeLabel(method.reduce((sum,g)=>sum+(g?.target||0),0))")
change("journal-ui.js","v===null?'Not tracked'","v===null?'Not applicable'")
change("journal-ui.js","if(!r)return d>=state.trackingSince?0:null;","if(!r)return null;")
change("calendar.js","esc(timeLabel(n.areas[id]))+'</b>","esc(timeLabel(n.areas[id]))+' / '+esc(timeLabel(n.areaTargets[id]))+'</b>")
change("enhanced.js","esc(timeLabel(stats.areas[id]))+'</b>","esc(timeLabel(stats.areas[id]))+' / '+esc(timeLabel(stats.plannedTargets[id]))+'</b>")
change("enhanced.js","Applicable target to date: '+esc(timeLabel(stats.target))","Weekly target: '+esc(timeLabel(stats.plannedTarget))+' · applicable to date: '+esc(timeLabel(stats.target))")
# Extend the original settings only; Today remains unchanged.
p=assets/"enhanced.js"
p.write_text(p.read_text()+r'''
(function(){
 const originalSettings=settings;
 const themeKey = 'daybook.appearance';
 const root = document.documentElement;
 function applyTheme(theme) {
   root.classList.toggle('console-theme', theme === 'console');
 }
 try {
   applyTheme(localStorage.getItem(themeKey));
 } catch (error) {
   applyTheme('regular');
 }

 function editTargets(kind){
   const initial=state.today;
   modal(kind==='schedule'?'Weekday and weekend targets':'Individual date targets',
    '<label for="targetDay">'+(kind==='schedule'?'Effective from':'Date')+'</label><input id="targetDay" type="date" min="'+initial+'" required value="'+initial+'"><div id="targetValues"></div><p class="meta">Past dates are preserved. Zero minutes means no requirement.</p>',
    'Save targets',()=>{
      const values={};
      for(const id of areaIds)values[id]=kind==='schedule'?{weekday:Number($('#targetW-'+id).value),weekend:Number($('#targetE-'+id).value)}:{minutes:Number($('#targetD-'+id).value),reset:$('#targetReset-'+id).checked};
      api('targetEdit',{kind,day:$('#targetDay').value,values});render();return true;
    });
   function paint(){
     const date=$('#targetDay').value;if(!date||date<initial)return;
     const config=api('targetConfig',{day:date});
     $('#targetValues').innerHTML=areaIds.map(id=>{const c=config[id];return '<fieldset class="target-field" data-color-key="'+id+'"><legend>'+esc(focusNames[id])+'</legend>'+
       (kind==='schedule'?'<label>Weekdays (minutes)<input type="number" required min="0" max="1440" id="targetW-'+id+'" value="'+c.weekday+'"></label><label>Weekends (minutes)<input type="number" required min="0" max="1440" id="targetE-'+id+'" value="'+c.weekend+'"></label>':
       '<label>Minutes<input type="number" required min="0" max="1440" id="targetD-'+id+'" value="'+c.minutes+'"></label><label><input type="checkbox" id="targetReset-'+id+'" '+(!c.overridden?'checked':'')+'> Use regular target</label>')+'</fieldset>';}).join('');
     if(kind==='date')for(const id of areaIds)$('#targetD-'+id).oninput=()=>{$('#targetReset-'+id).checked=false;};
   }
   $('#targetDay').onchange=paint;paint();
 }
 settings=function(){
   originalSettings();
   const status=api('autoBackupStatus'),where=status.external?'External folder selected':'Private app storage only';
   const desc=where+(status.lastLocal?' · Last saved '+stamp(status.lastLocal):' · No backup yet')+(status.error?' · '+status.error:'');
   screen.querySelector('.settings-list').insertAdjacentHTML('beforeend',
     setting('Method of 4 targets','Change weekday and weekend requirements from an effective date.','Edit','editTargets')+
     setting('Individual date targets','Adjust one date without affecting the regular schedule.','Edit date','dateTargets')+
     setting('Automatic backups',esc(desc),'Backup now','autoNow')+
     setting('External backup folder','Choose a folder outside this app so backups can survive uninstall.','Choose','autoFolder')+
     setting('Latest automatic backup','Restore the most recent private snapshot.','Restore','autoRestore'));
   screen.querySelector('.settings-list').insertAdjacentHTML('afterbegin',
     '<div class="card setting"><label for="appearance">Appearance</label>'+
     '<select id="appearance"><option value="regular">Regular</option>'+
     '<option value="console">Console</option></select></div>');
   const appearance = $('#appearance');
   appearance.value = root.classList.contains('console-theme') ? 'console' : 'regular';
   appearance.onchange = () => {
     applyTheme(appearance.value);
     try {
       localStorage.setItem(themeKey, appearance.value);
     } catch (error) {
       msg('Appearance could not be saved.');
     }
   };
   $('#editTargets').onclick=()=>editTargets('schedule');$('#dateTargets').onclick=()=>editTargets('date');
   $('#autoNow').onclick=()=>{api('autoBackupNow');msg('Backup requested. Check Settings for the last successful backup.');};
   $('#autoFolder').onclick=()=>api('autoBackupFolder');$('#autoRestore').onclick=()=>api('autoBackupRestore');
 };
})();
''')

# Keep the original controls and dated records while changing the dashboard entry points.
change("app.js", "if(view==='calendar')calendarPage();", "if(view==='learning')learningPage();else if(view==='calendar')calendarPage();")
change("app.js", "['notes','calendar','settings'].includes(value)", "['notes','calendar','settings','learning'].includes(value)")
change("app.js", "{id:'weekly', label:'Weekly', hint:'Persistent tasks'}", "{id:'weekly', label:'Weekly tasks', hint:'Persistent tasks'}")
change("app.js", "{id:'daily', label:'Daily', hint:'Every day'}", "{id:'daily', label:'Daily habits', hint:'Every day'}")
change("app.js", "if(g.timed){showModule(g.id);return;}", "if(g.timed){timeEntry(g.id);return;}")
change("app.js", "esc(daily.title)", "'Today’s journal'")
change("app.js", "timeLabel(g.target)+(g.seconds>g.target?", "(g.target?timeLabel(g.target):'Rest day')+(g.target>0&&g.seconds>g.target?")
change("app.js", "state=api('state');prepareLibraries();", "state=api('state');prepareLibraries();initializeGymTarget();$('#learning').className=['learning','module'].includes(view)?'active':'';")
change("app.js", "['today','goal','module'].includes(view)", "['today','goal'].includes(view)")
change("app.js", "if(view==='module'&&moduleBook){showModule(moduleArea,moduleDay);return true;}", "if(view==='module'){if(moduleBook)showModule(moduleArea,moduleDay);else go('learning');return true;}")
change("method.js", "function editGoal(g){", "function editGoal(g){\n if(g.timed){editMethodTarget(g);return;}")
change("method.js", "(area?'Reflection and history':'Check-in history')", "(area?'Time history':'Check-in history')")
change("modules.js", "(moduleBook?'Books':'Today')", "(moduleBook?'Books':'Learning')")
change("modules.js", "moduleBook?showModule(area,moduleDay):go('today')", "moduleBook?showModule(area,moduleDay):go('learning')")
change("modules.js", "+(checks||'<p class=\"module-empty\">'+(past?'No activity was recorded on this day.':'Add your '+kind+' tasks in the weekly plan.')+'</p>')", "+checks")
change("modules.js", "const name=r?.title||('No '+kind+' planned'),time=r?.start?(r.start+(r.end?' – '+r.end:'')):'No scheduled time';", "const name=r?.title||('No '+kind+' planned'),time=r?.start?(r.start+(r.end?' – '+r.end:'')):'';")
change("modules.js", "moduleWrite(area,null,p);render();", "moduleWrite(area,null,p);if(area==='four-physical')syncWorkoutDay(day,p.week[day]);render();")
change("app.js", "const pad=$('#dailyBody');", "renderCompletionSummary();\n const pad=$('#dailyBody');")
change("journal-ui.js", "const choose=x=>", "renderCalendarMode(d,history);\n const choose=x=>")
change("journal-ui.js", "screen.querySelectorAll('[data-remove]').forEach", "applyCalendarMode(d,history[d],rows);screen.querySelectorAll('[data-remove]').forEach")
change("index.html", 'id="calendar">Note Calendar</button></nav>', 'id="calendar">Calendar</button><button id="learning">Learning</button></nav>')
change("index.html", '<script src="enhanced.js"></script>', '<script src="enhanced.js"></script><script src="overview.js"></script><script src="learning.js"></script>')
for filename in ("overview.js", "learning.js"):
    (assets / filename).write_text(Path(__file__).with_name(filename).read_text())

change("app.js", "(g.target?timeLabel(g.target):'Rest day')", "(g.target?timeLabel(g.target):g.id===gymArea?'Rest day':'No target')")
change("method.js", "esc(timeLabel(g.target))+(g.seconds>g.target?", "(g.target?esc(timeLabel(g.target)):'No target')+(g.target>0&&g.seconds>g.target?")
change("journal-ui.js", "g?.timed&&active?timeLabel(g.seconds)+' / '+timeLabel(g.target)", "g?.timed&&active?timeLabel(g.seconds)+' / '+(g.target?timeLabel(g.target):a===gymArea?'Rest day':'No target')")
change("journal-ui.js", "const status=(v)=>!active?'Scheduled':v===null?'Not applicable':v>=1?'Complete':past?(v>0?'Partial':'Missed'):'Pending';", "const status=(v)=>!active?'Scheduled':v===null?'Not applicable':v>=1?'Complete':v>0?'Partial':past?'Missed':'Pending';")
change("journal-ui.js", "v>=1?'Complete':d===state.today?'Pending':v>0?'Partial':'Missed'", "v>=1?'Complete':v>0?'Partial':d===state.today?'Pending':'Missed'")
change("calendar.js", "esc(timeLabel(n.total))+'</b> / '", "esc(timeLabel(n.total))+' invested</b> / '")
