import React,{useState} from 'react';
import {Linking,Pressable,Text,View} from 'react-native';
const ink='#253C31',green='#315F48';
const text={fontSize:14,lineHeight:23,color:ink};
const heading={fontSize:16,fontWeight:'600',color:ink,marginTop:12};
export default function LearningPlan({result,sources}){
  const [revealed,setRevealed]=useState({}),[checked,setChecked]=useState({});
  const plan=result.plan||{};
  function refs(ids){return <View style={{flexDirection:'row',flexWrap:'wrap',gap:10}}>{(ids||[]).map(id=>{
    const citation=result.citations.find(c=>c.chunk_id===id),detail=plan.source_details?.[id];
    const file=sources.find(f=>f.id===citation?.file_id),url=detail?.url||file?.open_url;
    return <Pressable key={id} accessibilityRole="link" disabled={!url} onPress={()=>Linking.openURL(url).catch(()=>{})}><Text style={{fontSize:12,color:green}}>Source {result.citations.findIndex(c=>c.chunk_id===id)+1} ↗</Text></Pressable>;
  })}</View>;}
  function section(title,items){return items?.length?<View style={{gap:10}}><Text accessibilityRole="header" style={heading}>{title}</Text>{items.map((item,index)=><View key={index} style={{gap:4}}>
    <Text style={{...text,fontWeight:'600'}}>{item.title}{item.priority?` · ${item.priority}`:''}</Text><Text selectable style={text}>{item.text}</Text>{refs(item.chunk_ids)}
  </View>)}</View>:null;}
  return <View style={{gap:12}}>
    {!!plan.material_scope?.length&&<Text style={{fontSize:12,lineHeight:19,color:'#7C8677'}}>Based on: {plan.material_scope.map(item=>item.title).join(' · ')}</Text>}
    {result.content_type==='preview'&&<>
      {section('Key concepts before class',plan.key_concepts)}
      {section('Reading guide',plan.reading_guide)}
      {!!plan.checklist?.length&&<View style={{gap:8}}><Text accessibilityRole="header" style={heading}>Before-class checklist</Text>{plan.checklist.map((item,index)=><View key={index} style={{gap:4}}>
        <Pressable accessibilityRole="checkbox" accessibilityState={{checked:!!checked[index]}} onPress={()=>setChecked(v=>({...v,[index]:!v[index]}))}><Text style={text}>{checked[index]?'☑':'☐'} {item.title}</Text></Pressable>
        <Text style={text}>{item.text}</Text>{refs(item.chunk_ids)}
      </View>)}</View>}
    </>}
    {result.content_type==='review'&&<>
      {section('Core knowledge',plan.core_concepts)}
      {section('Compare the ideas',plan.comparisons)}
      {section('Apply what you learned',plan.examples)}
      {section('Common misconceptions',plan.misconceptions)}
      {!!plan.self_checks?.length&&<View style={{gap:12}}><Text accessibilityRole="header" style={heading}>Check your understanding</Text>{plan.self_checks.map((item,index)=><View key={index} style={{gap:6}}>
        <Text style={text}>{index+1}. {item.question}</Text>
        <Pressable accessibilityRole="button" onPress={()=>setRevealed(v=>({...v,[index]:!v[index]}))}><Text style={{color:green,fontWeight:'600'}}>{revealed[index]?'Hide answer':'Show model answer'}</Text></Pressable>
        {revealed[index]&&<><Text selectable style={text}>{item.answer}</Text>{refs(item.chunk_ids)}</>}
      </View>)}</View>}
      {section('What to revisit next',plan.next_steps)}
    </>}
  </View>;
}
