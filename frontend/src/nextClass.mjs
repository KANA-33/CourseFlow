// Resolve wall-clock class times in the course's timezone, independent of device timezone.
function wallParts(date,zone){
  const parts=new Intl.DateTimeFormat('en-CA',{timeZone:zone,year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'}).formatToParts(date);
  return Object.fromEntries(parts.filter(p=>p.type!=='literal').map(p=>[p.type,Number(p.value)]));
}
function wallInstant(year,month,day,hour,minute,zone){
  const target=Date.UTC(year,month-1,day,hour,minute);
  let guess=target;
  for(let i=0;i<3;i++){
    const p=wallParts(new Date(guess),zone);
    guess+=target-Date.UTC(p.year,p.month-1,p.day,p.hour,p.minute,p.second);
  }
  const p=wallParts(new Date(guess),zone);
  return p.year===year&&p.month===month&&p.day===day&&p.hour===hour&&p.minute===minute?guess:null;
}
export function nextClassPreviews(courses,schedules,now=new Date()){
  const current=+now;
  if(!Number.isFinite(current))return [];
  const candidates=[];
  for(const course of courses){
    const rule=schedules[course.id];
    if(!rule?.days?.length||!/^\d{2}:\d{2}$/.test(rule.start_time)||!rule.time_zone)continue;
    try{
      const p=wallParts(now,rule.time_zone);
      const [hour,minute]=rule.start_time.split(':').map(Number);
      if(hour>23||minute>59)continue;
      for(let offset=0;offset<8;offset++){
        const day=new Date(Date.UTC(p.year,p.month-1,p.day+offset));
        if(!rule.days.includes((day.getUTCDay()+6)%7))continue;
        const at=wallInstant(day.getUTCFullYear(),day.getUTCMonth()+1,day.getUTCDate(),hour,minute,rule.time_zone);
        if(at===null||at<=current||rule.valid_from&&at<Date.parse(rule.valid_from)||rule.valid_until&&at>=Date.parse(rule.valid_until))continue;
        candidates.push({course,startsAt:new Date(at).toISOString(),timeZone:rule.time_zone});break;
      }
    }catch{/* Invalid or unsupported timezone: do not guess a class time. */}
  }
  candidates.sort((a,b)=>Date.parse(a.startsAt)-Date.parse(b.startsAt)||String(a.course.id).localeCompare(String(b.course.id)));
  if(!candidates.length)return [];
  const zone=candidates[0].timeZone;
  const dateKey=item=>{const p=wallParts(new Date(item.startsAt),zone);return `${p.year}-${p.month}-${p.day}`;};
  const day=dateKey(candidates[0]);
  return candidates.filter(item=>dateKey(item)===day);
}
export function nextClassPreview(courses,schedules,now=new Date()){
  return nextClassPreviews(courses,schedules,now)[0]||null;
}
export function classTimeLabel(item){
  return new Intl.DateTimeFormat('en-US',{timeZone:item.timeZone,weekday:'short',month:'short',day:'numeric',hour:'numeric',minute:'2-digit',timeZoneName:'short'}).format(new Date(item.startsAt));
}
