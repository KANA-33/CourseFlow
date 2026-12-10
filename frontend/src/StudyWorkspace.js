import React,{useEffect,useRef,useState} from 'react';
import {ActivityIndicator,Linking,Pressable,ScrollView,StyleSheet,Text,TextInput,View} from 'react-native';
import {api} from './api';
import Feather from '@expo/vector-icons/Feather';
import LearningPlan from './LearningPlan';
import {orderStudySources,preferredStudySource} from './studySources.mjs';
import {Animated,Chevron,PressableScale,ScreenTransition,enter,haptic,leave} from './motion';

const labels={preview:'Preview',review:'Review',quiz:'Practice quiz'};
function Button({title,onPress,disabled,active,secondary,scaleTo=0.97}){
  return <PressableScale scaleTo={scaleTo} accessibilityRole="button" accessibilityLabel={title} disabled={disabled} onPress={onPress} style={({pressed})=>[s.button,s.colorTransition,active&&s.active,secondary&&s.secondary,disabled?{opacity:.5}:pressed&&{opacity:.85}]}><Animated.Text style={[s.buttonText,s.textTransition,active&&{color:'white'}]}>{title}</Animated.Text></PressableScale>;
}

export default function StudyWorkspace({course,mode,onChooseCourse}){
  const [sources,setSources]=useState([]),[history,setHistory]=useState([]),[source,setSource]=useState(null);
  const [topic,setTopic]=useState(''),[result,setResult]=useState(null),[error,setError]=useState('');
  const [busy,setBusy]=useState(false),[progress,setProgress]=useState(''),[loading,setLoading]=useState(true);
  const [answers,setAnswers]=useState({}),[score,setScore]=useState(null);
  const [videoData,setVideoData]=useState(null),[videoBusy,setVideoBusy]=useState(false),[videoError,setVideoError]=useState('');
  const videoRequest=useRef(0);
  useEffect(()=>{videoRequest.current++;setVideoBusy(false);setVideoError('');setVideoData(result?.plan?.video_recommendations||null);},[result?.id]);
  const [quizReview, setQuizReview] = useState(null);
  const [extraSources,setExtraSources]=useState([]),[showRange,setShowRange]=useState(false),[materialScopes,setMaterialScopes]=useState({});
  const historyRef=useRef([]);historyRef.current=history;
  const scopeVersion=useRef(0);
  const [showFiles,setShowFiles]=useState(false);
  const [pageContent,setPageContent]=useState(null),[pageLoading,setPageLoading]=useState(false),[pageError,setPageError]=useState('');
  const [readingWarnings,setReadingWarnings]=useState([]),[readings,setReadings]=useState([]);
  const alive=useRef(true),inflight=useRef(false);
  const currentMode=useRef(mode);currentMode.current=mode;
  useEffect(()=>{
    alive.current=true;
    if(!course){setLoading(false);return()=>{alive.current=false;};}
    async function load(){
      try{
        const files=orderStudySources(await api.studySources(course.id),course);if(!alive.current)return;
        setSources(files);setSource(preferredStudySource(files,mode)?.id ?? null);
        const saved=await api.studyHistory(course.id);if(alive.current){setHistory(saved);const preferred=preferredStudySource(files,mode);setResult(saved.find(item=>item.file_id===preferred?.id&&item.content_type===mode)||null);}
      }catch(e){if(alive.current)setError(e.message);}
      finally{if(alive.current)setLoading(false);}
    }
    load();return()=>{alive.current=false;};
  },[course?.id]);
  useEffect(()=>{setResult(null);setScore(null);setAnswers({});setQuizReview(null);const preferred=preferredStudySource(sources,mode);if(preferred)setSource(preferred.id);},[mode,sources]);
  useEffect(()=>{
    let active=true;
    scopeVersion.current++;setMaterialScopes({});setShowRange(false);
    const saved=historyRef.current.find(item=>item.file_id===source&&item.content_type===mode);
    setResult(saved||null);setExtraSources(saved?.plan?.source_file_ids?.filter(id=>id!==source)||[]);
    setPageContent(null);setPageError('');setReadingWarnings([]);setReadings([]);
    const selected=sources.find(item=>item.id===source);
    if(selected?.kind!=='Page'){setPageLoading(false);return()=>{active=false;};}
    setPageLoading(true);
    api.studySourceContent(course.id,source).then(value=>{if(active)setPageContent(value);})
      .catch(e=>{if(active)setPageError(e.message);}).finally(()=>{if(active)setPageLoading(false);});
    return()=>{active=false;};
  },[source,course?.id,sources,mode]);
  function choose(item, review = null) {
    setResult(item);
    setQuizReview(review);
    setAnswers({});
    setScore(null);
    setError('');
  }
  async function checkMaterials(ids){
    if(inflight.current)return;
    const version=scopeVersion.current;
    inflight.current=true;setBusy(true);setError('');setProgress('Checking selected materials and reading access…');
    try{
      const scopes=await Promise.all(ids.map(id=>api.studySourceScope(course.id,id)));
      if(!alive.current||version!==scopeVersion.current)return;
      setMaterialScopes(Object.fromEntries(scopes.map(scope=>[scope.id,scope])));
      setReadingWarnings([...new Set(scopes.flatMap(scope=>scope.warnings||[]))]);
      setReadings(scopes.flatMap(scope=>scope.readings||[]));
    }catch(e){if(alive.current&&version===scopeVersion.current)setError(e.message);}
    finally{inflight.current=false;if(alive.current){setBusy(false);setProgress('');}}
  }
  async function generate(type, review = null){
    const file = sources.find(item => item.id === (review?.file_id ?? source));
    if (inflight.current || !file) return;
    const ids=review?(review.plan?.source_file_ids||[file.id]):[file.id,...(mode==='review'?extraSources:[])];
    if(!ids.every(id=>materialScopes[id])){await checkMaterials(ids);return;}
    if(ids.some(id=>!materialScopes[id].readable)){setError('A selected material has no readable text. Choose another source.');return;}
    const studyTopic = (review ? review.topic || review.title : topic.trim() || file.title).slice(0, 500);
    inflight.current=true;setBusy(true);setError('');setProgress('Preparing and indexing your course document…');
    try{
      const prepared=await Promise.all(ids.map(id=>api.prepareStudySource(course.id,id)));
      if(alive.current){setReadingWarnings([...new Set(prepared.flatMap(value=>value.warnings||[]))]);setReadings(prepared.flatMap(value=>value.readings||[]));}
      if(!alive.current)return;
      setProgress(`Generating ${labels[type].toLowerCase()}…`);
      const value=await api.generateStudy(course.id,{file_id:file.id,topic:studyTopic,content_type:type,additional_file_ids:ids.filter(id=>id!==file.id),...(review?{review_id:review.id}:{})});
      if (alive.current) {
        if (currentMode.current === mode) { choose(value, review); haptic.success(); }
        setHistory(current => [value, ...current.filter(entry => entry.id !== value.id)].slice(0,30));
      }
    }catch(e){if(alive.current){setError(e.message);haptic.error();}}
    finally{inflight.current=false;if(alive.current){setBusy(false);setProgress('');}}
  }
  async function findVideos(){
    if(videoBusy||!result)return;
    const version=++videoRequest.current;
    setVideoBusy(true);setVideoError('');
    try{
      const value=await api.studyVideos(course.id,result.id);
      if(alive.current&&version===videoRequest.current){
        setVideoData(value);
        setHistory(current=>current.map(item=>item.id===result.id?{...item,plan:{...item.plan,video_recommendations:value}}:item));
      }
    }catch(e){if(alive.current&&version===videoRequest.current)setVideoError(e.message);}
    finally{if(alive.current&&version===videoRequest.current)setVideoBusy(false);}
  }
  async function submit(){
    if(inflight.current)return;
    inflight.current=true;setBusy(true);setError('');
    try{
      const value=await api.submitStudyQuiz(course.id,result.id,result.questions.map((_,i)=>answers[i]));
      if(alive.current){setScore(value);haptic.success();}
    }catch(e){if(alive.current){setError(e.message);haptic.error();}}
    finally{inflight.current=false;if(alive.current)setBusy(false);}
  }
  const selected=sources.find(f=>f.id===source);
  const selectedIds=[source,...(mode==='review'?extraSources:[])];
  const scopeReady=selectedIds.every(id=>materialScopes[id]);
  const stale=result&&selectedIds.some(id=>materialScopes[id]&&result.plan?.source_fingerprints?.[id]!==materialScopes[id].fingerprint);
  const shown=history.filter(item=>item.file_id===source&&(mode==='preview'?item.content_type==='preview':item.content_type!=='preview'));
  const canQuizReview = result?.content_type === 'review' && sources.some(file => file.id === result.file_id);
  return <ScreenTransition screenKey={mode} skipInitial style={{gap:14}}>
    <Pressable accessibilityRole="button" accessibilityLabel="Choose course" onPress={onChooseCourse} disabled={busy} style={({pressed})=>pressed&&{opacity:.55}}><Text style={s.title}>{course?.code || 'Choose a course'}</Text><Text style={s.muted}>{course?.name}</Text></Pressable>
    <View style={s.card}>
      <Text accessibilityRole="header" style={s.label}>Pick a class or file to study</Text>
      {loading?<Text style={s.muted}>Loading class pages and documents…</Text>:sources.length?<>
        <Pressable accessibilityRole="button" accessibilityLabel={selected ? `Choose study material. Selected: ${selected.title}` : 'Choose study material'}
          accessibilityState={{ expanded: showFiles, disabled: busy }} disabled={busy}
          onPress={()=>setShowFiles(value=>!value)} style={({pressed})=>[s.button,s.filePicker,busy?{opacity:.5}:pressed&&{opacity:.7}]}>
          <Text style={[s.buttonText,s.fileName]}>{selected?.title || 'Choose study material'}</Text>
          <Chevron open={showFiles} size={18} color="#315F48" />
        </Pressable>
        {showFiles&&<Animated.View entering={enter.reveal} exiting={leave.fade}><ScrollView style={{maxHeight:240}} nestedScrollEnabled>{sources.map(file=><Pressable key={file.id} disabled={busy} accessibilityRole="radio" accessibilityState={{checked:source===file.id}} accessibilityLabel={file.title} onPress={()=>{if(source!==file.id)haptic.select();setSource(file.id);setShowFiles(false);}} style={({pressed})=>[s.source,s.colorTransition,source===file.id&&s.selected,pressed&&{opacity:.6}]}><Text style={s.body}>{source===file.id?'● ':'○ '}{file.title}{file.kind==='Page'?' · Class page':''}</Text></Pressable>)}</ScrollView></Animated.View>}
      </>:<Text style={s.muted}>No accessible class pages or documents found. Check Materials for this course.</Text>}
    </View>
    {mode==='review'&&sources.length>1&&<View style={s.card}>
      <Button title={showRange?'Hide review range':'Include more classes or exam materials'} disabled={busy} onPress={()=>setShowRange(v=>!v)}/>
      {showRange&&<ScrollView style={{maxHeight:220}} nestedScrollEnabled>{sources.filter(item=>item.id!==source).map(item=><Pressable key={item.id} accessibilityRole="checkbox" accessibilityState={{checked:extraSources.includes(item.id)}} disabled={busy}
        onPress={()=>{setExtraSources(current=>current.includes(item.id)?current.filter(id=>id!==item.id):current.length<7?[...current,item.id]:current);setMaterialScopes({});}} style={s.source}>
        <Text style={s.body}>{extraSources.includes(item.id)?'☑':'☐'} {item.title}</Text>
      </Pressable>)}</ScrollView>}
      <Text style={s.muted}>{1+extraSources.length} selected materials · up to 8</Text>
    </View>}
    {!!selected&&<View style={s.card}>
      <Text accessibilityRole="header" style={s.label}>Generation scope</Text>
      <Text style={s.body}>{selectedIds.map(id=>sources.find(item=>item.id===id)?.title).filter(Boolean).join(' · ')}</Text>
      <Text style={s.muted}>{mode==='preview'?'Pre-class preparation · approximately 5–10 minutes':'Post-class knowledge, comparisons, self-checks and next steps'}</Text>
      <Text style={s.muted}>{scopeReady?'Materials checked. Read the access notes below before generating.':'Check materials first to see what can be read. This step does not generate AI content.'}</Text>
      {!!stale&&<Text accessibilityRole="alert" style={s.error}>The materials or selected range differ from this saved content. Generate an update to use the current materials.</Text>}
      {scopeReady&&<Button title="Recheck materials for updates" disabled={busy} onPress={()=>checkMaterials(selectedIds)}/>}
    </View>}
    {selected?.kind==='Page'&&<>
      <Pressable accessibilityRole="link" accessibilityLabel="View original class page"
        onPress={()=>Linking.openURL(pageContent?.open_url||selected.open_url).catch(()=>setError('Could not open the original class page.'))}
        style={{flexDirection:'row',alignItems:'center',gap:8,minHeight:44,paddingHorizontal:4}}>
        <Feather name="external-link" size={16} color="#315F48"/>
        <Text style={s.buttonText}>View original class page</Text>
      </Pressable>
      {!!pageError&&<Text accessibilityRole="alert" style={s.error}>{pageError}</Text>}
    </>}
    {readingWarnings.map((warning,index)=><Text key={index} accessibilityRole="alert" style={s.error}>{warning}</Text>)}
    {readings.length>0&&<View style={s.card}><Text style={s.label}>Reading access</Text>{readings.map((reading,index)=><Text key={index} style={s.muted}>{reading.status==='read'?'✓ Read':'↗ Open original'} · {reading.title}</Text>)}</View>}
    {!loading && sources.length > 0 && <>
      <View style={s.card}>
        <Text accessibilityRole="header" style={s.label}>What should we focus on?</Text>
        <TextInput accessibilityLabel="What should we focus on? Optional" placeholder="e.g. Explain the main idea" value={topic} onChangeText={setTopic} maxLength={500} editable={!busy} style={s.input}/>
        <Text style={s.muted}>Optional. Add a topic to narrow the focus.</Text>
      </View>
      <View style={s.actions}>
        <Button title={!scopeReady?'Check materials':result?.content_type===mode?(mode==='preview'?'Update preview':'Update review'):(mode==='preview'?'Generate preview':'Generate review')} disabled={busy||pageLoading||!!pageError} active onPress={()=>generate(mode)}/>
      </View>
    </>}
    {!!progress&&<Animated.View key={progress} entering={enter.fade} style={s.progress}><ActivityIndicator size="small" color="#315F48"/><Text accessibilityRole="alert" style={[s.body,{flex:1}]}>{progress}</Text></Animated.View>}
    {!!error&&<Animated.Text entering={enter.reveal} accessibilityRole="alert" style={s.error}>{error}</Animated.Text>}
    {result&&<Animated.View key={`${result.id}:${score?'scored':''}`} entering={enter.rise} style={s.card}><Text style={s.muted}>{labels[result.content_type]} · AI generated</Text><Text style={s.title}>{result.title}</Text>
      {result.content_type==='review'&&<>
        <Text selectable style={s.body}>{result.summary}</Text>
        {canQuizReview && <Button title={!(result.plan?.source_file_ids||[result.file_id]).every(id=>materialScopes[id])?'Check quiz materials':'Take practice quiz'} active disabled={busy} onPress={() => generate('quiz', result)} />}
      </>}
      {result.content_type==='preview'&&<><Text selectable style={s.body}>{result.overview}</Text><Text style={s.label}>Learning objectives</Text>{result.learning_objectives.map((x,i)=><Text key={i} style={s.body}>• {x}</Text>)}<Text style={s.label}>Think before class</Text>{result.preparation_questions.map((x,i)=><Text key={i} style={s.body}>{i+1}. {x}</Text>)}</>}
      {['preview','review'].includes(result.content_type)&&<LearningPlan key={result.id} result={result} sources={sources}/>}
      {result.content_type==='quiz'&&<>
        {score ? <>
          <Animated.View entering={enter.pop_in} style={s.scorePanel}>
            <Text accessibilityRole="alert" style={s.title}>Score: {score.score} / {score.max_score}</Text>
          </Animated.View>
          {(score.feedback || []).map((item, index) => {
            const question = result.questions[index];
            return <View key={index} style={s.quizFeedback}>
              <Text style={s.label}>{index + 1}. {question.prompt}</Text>
              <Text style={item.correct ? s.body : s.error}>{item.correct ? 'Correct' : 'Incorrect'}</Text>
              {!item.correct && <Text style={s.body}>Your answer: {question.choices[answers[index]]}</Text>}
              <Text style={s.body}>Correct answer: {question.choices[item.correct_choice]}</Text>
              {!!item.explanation&&<Text style={s.body}>{item.explanation}</Text>}
              {!!item.next_step&&<Text style={s.muted}>{item.next_step}</Text>}
            </View>;
          })}
        </> : <>
          {result.questions.map((q,i)=><View key={i} style={{gap:7,marginVertical:12}}><Text style={s.label}>{i+1}. {q.prompt}</Text>{q.choices.map((text,index)=><Button key={index} scaleTo={0.98} title={`${String.fromCharCode(65+index)}. ${text}`} disabled={busy} active={answers[i]===index} onPress={()=>{if(answers[i]!==index)haptic.select();setAnswers(current=>({...current,[i]:index}));}}/>)}</View>)}
          <Button title="Submit answers" active disabled={busy||result.questions.some((_,i)=>answers[i]===undefined)} onPress={submit}/>
        </>}
        {quizReview && <Button title="Back to review" disabled={busy} onPress={() => choose(quizReview)} />}
      </>}
      <Text style={s.label}>Sources</Text>{result.citations.map((c,i)=>{const file=sources.find(f=>f.id===c.file_id),detail=result.plan?.source_details?.[c.chunk_id],url=detail?.url||file?.open_url;return <Pressable key={i} accessibilityRole="link" disabled={!url} onPress={()=>Linking.openURL(url).catch(()=>setError('Could not open the source.'))}><Text style={s.muted}>{file?.title || `Document ${c.file_id}`}{c.source_page?` · ${file?.kind==='Page'?'section':'page'} ${c.source_page}`:''}</Text></Pressable>;})}
      <Text style={s.muted}>Check the cited course material when an explanation seems unclear.</Text>
      <View style={{gap:10,borderTopWidth:1,borderTopColor:'#E5E9DF',paddingTop:12}}>
        <Text accessibilityRole="header" style={s.label}>Recommended videos</Text>
        {!videoData&&<Button title={videoBusy?'Finding relevant videos…':'Find related videos'} disabled={videoBusy||busy} onPress={findVideos}/>}
        {!!videoError&&<Text accessibilityRole="alert" style={s.error}>{videoError}</Text>}
        {videoData?.items?.slice(0,2).map(video=><Pressable key={video.url} accessibilityRole="link" accessibilityLabel={`Watch ${video.title}`}
          onPress={()=>Linking.openURL(video.url).catch(()=>setVideoError('Could not open YouTube.'))}>
          <Text style={[s.body,{color:'#315F4B',textDecorationLine:'underline'}]}>{video.title} ↗</Text>
        </Pressable>)}
        {videoData&&!videoData.items?.length&&<><Text style={s.muted}>No sufficiently relevant videos could be verified. Try again later.</Text><Button title="Retry video search" disabled={videoBusy} onPress={findVideos}/></>}
      </View>
    </Animated.View>}
    {!!shown.length&&<Animated.View entering={enter.fade} style={s.card}><Text style={s.title}>Saved learning content</Text>{shown.map(item=><Button key={item.id} scaleTo={0.98} title={`${labels[item.content_type]} · ${item.title}`} disabled={busy} active={result?.id===item.id} onPress={()=>{choose(item);haptic.select();}}/>)}</Animated.View>}
  </ScreenTransition>;
}

const s=StyleSheet.create({
  progress: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  textTransition: { transitionProperty: 'color', transitionDuration: 180, transitionTimingFunction: 'ease-out' },
  colorTransition: { transitionProperty: 'backgroundColor', transitionDuration: 180, transitionTimingFunction: 'ease-out' },
  actions: { gap: 8 },
  secondary: { backgroundColor: 'transparent', borderWidth: 1, borderColor: '#C7D4C5' },
  scorePanel: { backgroundColor: '#E9EFDF', padding: 14, borderRadius: 9 },
  filePicker: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 12 },
  fileName: { flex: 1 },
  quizFeedback: { gap: 4, borderTopWidth: 1, borderTopColor: '#E5E9DF', paddingTop: 10 },
  card:{padding:20,borderRadius:15,borderWidth:1,borderColor:'#E5E9DF',backgroundColor:'white',gap:12},title:{fontSize:19,fontWeight:'600',color:'#253C31'},label:{fontSize:14,fontWeight:'600',color:'#253C31',marginTop:6},body:{fontSize:14,lineHeight:23,color:'#253C31'},muted:{fontSize:12,lineHeight:19,color:'#7C8677'},input:{borderWidth:1,borderColor:'#E5E9DF',borderRadius:9,padding:12,fontSize:14,color:'#253C31'},button:{padding:13,borderRadius:9,backgroundColor:'#E9EFDF'},active:{backgroundColor:'#315F48'},buttonText:{fontSize:13,lineHeight:20,color:'#315F48'},source:{padding:11,borderRadius:8,borderWidth:1,borderColor:'#E5E9DF'},selected:{backgroundColor:'#EDF2E5',borderColor:'#315F48'},error:{color:'#A8382A',fontSize:13,lineHeight:20}});
