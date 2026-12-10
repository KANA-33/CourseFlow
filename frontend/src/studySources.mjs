const months={jan:1,feb:2,mar:3,apr:4,may:5,jun:6,jul:7,aug:8,sep:9,oct:10,nov:11,dec:12};
export function classDate(source,course,now=new Date()){
  if(source.kind!=='Page')return null;
  const match=source.title.match(/\b(Jan\w*|Feb\w*|Mar\w*|Apr\w*|May|Jun\w*|Jul\w*|Aug\w*|Sep\w*|Oct\w*|Nov\w*|Dec\w*)\.?\s+(\d{1,2})\b/i);
  if(!match)return null;
  const year=Number(`${course.code||''} ${course.name||''}`.match(/20\d{2}/)?.[0]||now.getFullYear());
  const month=months[match[1].slice(0,3).toLowerCase()],day=Number(match[2]);
  const date=new Date(year,month-1,day,12);
  if(date.getMonth()!==month-1||date.getDate()!==day)return null;
  return `${year}-${String(month).padStart(2,'0')}-${String(day).padStart(2,'0')}`;
}
export function orderStudySources(sources,course,now=new Date()){
  return sources.map(source=>({...source,classDate:classDate(source,course,now)})).sort((a,b)=>{
    if(a.classDate&&b.classDate)return a.classDate.localeCompare(b.classDate)||a.title.localeCompare(b.title,undefined,{numeric:true});
    return a.classDate?-1:b.classDate?1:0;
  });
}
export function preferredStudySource(sources,mode,now=new Date()){
  const today=`${now.getFullYear()}-${String(now.getMonth()+1).padStart(2,'0')}-${String(now.getDate()).padStart(2,'0')}`;
  const dated=sources.filter(source=>source.classDate);
  const preferred=mode==='preview'?dated.find(source=>source.classDate>=today):dated.filter(source=>source.classDate<=today).at(-1);
  return preferred||dated.at(-1)||sources[0]||null;
}
