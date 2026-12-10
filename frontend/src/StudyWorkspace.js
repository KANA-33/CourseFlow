import React,{useEffect,useRef,useState} from 'react';
import {ActivityIndicator,Linking,Pressable,ScrollView,StyleSheet,Text,TextInput,View} from 'react-native';
import {api} from './api';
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
  const [quizReview, setQuizReview] = useState(null);
  const [showFiles,setShowFiles]=useState(false);
  const alive=useRef(true),inflight=useRef(false);
  const currentMode=useRef(mode);currentMode.current=mode;
  useEffect(()=>{
    alive.current=true;
    if(!course){setLoading(false);return()=>{alive.current=false;};}
    async function load(){
      try{
        const files=await api.studySources(course.id);if(!alive.current)return;
        setSources(files);setSource(files[0]?.id ?? null);
        const saved=await api.studyHistory(course.id);if(alive.current)setHistory(saved);
      }catch(e){if(alive.current)setError(e.message);}
      finally{if(alive.current)setLoading(false);}
    }
    load();return()=>{alive.current=false;};
  },[course?.id]);
  useEffect(()=>{setResult(null);setScore(null);setAnswers({});setQuizReview(null);},[mode]);
  function choose(item, review = null) {
    setResult(item);
    setQuizReview(review);
    setAnswers({});
    setScore(null);
    setError('');
  }
  async function generate(type, review = null){
    const file = sources.find(item => item.id === (review?.file_id ?? source));
    if (inflight.current || !file) return;
    const studyTopic = (review ? review.topic || review.title : topic.trim() || file.title).slice(0, 500);
    inflight.current=true;setBusy(true);setError('');setProgress('Preparing and indexing your course document…');
    try{
      await api.prepareStudySource(course.id,file.id);
      if(!alive.current)return;
      setProgress(`Generating ${labels[type].toLowerCase()}…`);
      const value=await api.generateStudy(course.id,{file_id:file.id,topic:studyTopic,content_type:type});
      if (alive.current) {
        if (currentMode.current === mode) { choose(value, review); haptic.success(); }
        setHistory(current => [value, ...current.filter(entry => entry.id !== value.id)].slice(0,30));
      }
    }catch(e){if(alive.current){setError(e.message);haptic.error();}}
    finally{inflight.current=false;if(alive.current){setBusy(false);setProgress('');}}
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
  const shown=history.filter(item=>mode==='preview'?item.content_type==='preview':item.content_type!=='preview');
  const canQuizReview = result?.content_type === 'review' && sources.some(file => file.id === result.file_id);
  return <ScreenTransition screenKey={mode} skipInitial style={{gap:14}}>
    <Pressable accessibilityRole="button" accessibilityLabel="Choose course" onPress={onChooseCourse} disabled={busy} style={({pressed})=>pressed&&{opacity:.55}}><Text style={s.title}>{course?.code || 'Choose a course'}</Text><Text style={s.muted}>{course?.name}</Text></Pressable>
    <View style={s.card}>
      <Text accessibilityRole="header" style={s.label}>Pick a file to study</Text>
      {loading?<Text style={s.muted}>Loading course documents…</Text>:sources.length?<>
        <Pressable accessibilityRole="button" accessibilityLabel={selected ? `Choose a file. Selected: ${selected.title}` : 'Choose a file'}
          accessibilityState={{ expanded: showFiles, disabled: busy }} disabled={busy}
          onPress={()=>setShowFiles(value=>!value)} style={({pressed})=>[s.button,s.filePicker,busy?{opacity:.5}:pressed&&{opacity:.7}]}>
          <Text style={[s.buttonText,s.fileName]}>{selected?.title || 'Choose a file'}</Text>
          <Chevron open={showFiles} size={18} color="#315F48" />
        </Pressable>
        {showFiles&&<Animated.View entering={enter.reveal} exiting={leave.fade}><ScrollView style={{maxHeight:240}} nestedScrollEnabled>{sources.map(file=><Pressable key={file.id} disabled={busy} accessibilityRole="radio" accessibilityState={{checked:source===file.id}} accessibilityLabel={file.title} onPress={()=>{if(source!==file.id)haptic.select();setSource(file.id);setShowFiles(false);}} style={({pressed})=>[s.source,s.colorTransition,source===file.id&&s.selected,pressed&&{opacity:.6}]}><Text style={s.body}>{source===file.id?'● ':'○ '}{file.title}</Text></Pressable>)}</ScrollView></Animated.View>}
      </>:<Text style={s.muted}>No accessible PDF, PPTX, TXT or MD documents found. Check Materials for this course.</Text>}
    </View>
    {!loading && sources.length > 0 && <>
      <View style={s.card}>
        <Text accessibilityRole="header" style={s.label}>What should we focus on?</Text>
        <TextInput accessibilityLabel="What should we focus on? Optional" placeholder="e.g. Explain the main idea" value={topic} onChangeText={setTopic} maxLength={500} editable={!busy} style={s.input}/>
        <Text style={s.muted}>Optional. Add a topic to narrow the focus.</Text>
      </View>
      <View style={s.actions}>
        <Button title={mode==='preview'?'Generate preview':'Generate review'} disabled={busy} active onPress={()=>generate(mode)}/>
        {mode==='review'&&<Button title="Generate practice quiz" secondary disabled={busy} onPress={()=>generate('quiz')}/>}
      </View>
    </>}
    {!!progress&&<Animated.View key={progress} entering={enter.fade} style={s.progress}><ActivityIndicator size="small" color="#315F48"/><Text accessibilityRole="alert" style={[s.body,{flex:1}]}>{progress}</Text></Animated.View>}
    {!!error&&<Animated.Text entering={enter.reveal} accessibilityRole="alert" style={s.error}>{error}</Animated.Text>}
    {result&&<Animated.View key={`${result.id}:${score?'scored':''}`} entering={enter.rise} style={s.card}><Text style={s.muted}>{labels[result.content_type]} · AI generated</Text><Text style={s.title}>{result.title}</Text>
      {result.content_type==='review'&&<>
        <Text selectable style={s.body}>{result.summary}</Text>
        {canQuizReview && <Button title="Take practice quiz" active disabled={busy} onPress={() => generate('quiz', result)} />}
      </>}
      {result.content_type==='preview'&&<><Text selectable style={s.body}>{result.overview}</Text><Text style={s.label}>Learning objectives</Text>{result.learning_objectives.map((x,i)=><Text key={i} style={s.body}>• {x}</Text>)}<Text style={s.label}>Think before class</Text>{result.preparation_questions.map((x,i)=><Text key={i} style={s.body}>{i+1}. {x}</Text>)}</>}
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
            </View>;
          })}
        </> : <>
          {result.questions.map((q,i)=><View key={i} style={{gap:7,marginVertical:12}}><Text style={s.label}>{i+1}. {q.prompt}</Text>{q.choices.map((text,index)=><Button key={index} scaleTo={0.98} title={`${String.fromCharCode(65+index)}. ${text}`} disabled={busy} active={answers[i]===index} onPress={()=>{if(answers[i]!==index)haptic.select();setAnswers(current=>({...current,[i]:index}));}}/>)}</View>)}
          <Button title="Submit answers" active disabled={busy||result.questions.some((_,i)=>answers[i]===undefined)} onPress={submit}/>
        </>}
        {quizReview && <Button title="Back to review" disabled={busy} onPress={() => choose(quizReview)} />}
      </>}
      <Text style={s.label}>Sources</Text>{result.citations.map((c,i)=>{const file=sources.find(f=>f.id===c.file_id);return <Pressable key={i} accessibilityRole="link" disabled={!file?.open_url} onPress={()=>Linking.openURL(file.open_url).catch(()=>setError('Could not open the source.'))}><Text style={s.muted}>{file?.title || `Document ${c.file_id}`}{c.source_page?` · page ${c.source_page}`:''}</Text></Pressable>;})}
      <Text style={s.muted}>Check the cited course material when an explanation seems unclear.</Text>
      <Button title="Search YouTube for this topic" onPress={()=>Linking.openURL(`https://www.youtube.com/results?search_query=${encodeURIComponent(topic.trim()||result.title)}`).catch(()=>setError('Could not open YouTube.'))}/>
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
