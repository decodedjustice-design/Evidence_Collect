import React, { useEffect, useState } from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import './index.css';
import { AppShell } from './components/AppShell';
import Upload from './pages/Upload';
import { Allegations, Communications, Dashboard, Evidence, Issues, Packets, People, Records, Timeline } from './pages/pages';
import { initialData, loadData, saveData, type BinderData } from './utils/storage';
import type { EvidenceItem } from './types/models';
function App(){const [data,setData]=useState<BinderData>(()=>typeof localStorage==='undefined'?initialData:loadData()); useEffect(()=>saveData(data),[data]); const addEvidence=(item:EvidenceItem)=>setData(d=>({...d,evidence:[item,...d.evidence]})); return <BrowserRouter><AppShell><Routes><Route path="/" element={<Dashboard data={data}/>}/><Route path="/upload" element={<Upload items={data.evidence} onAdd={addEvidence}/>}/><Route path="/evidence" element={<Evidence data={data}/>}/><Route path="/timeline" element={<Timeline data={data}/>}/><Route path="/people" element={<People data={data}/>}/><Route path="/allegations" element={<Allegations data={data}/>}/><Route path="/issues" element={<Issues data={data}/>}/><Route path="/communications" element={<Communications data={data}/>}/><Route path="/records" element={<Records data={data}/>}/><Route path="/packets" element={<Packets data={data}/>}/></Routes></AppShell></BrowserRouter>}
ReactDOM.createRoot(document.getElementById('root')!).render(<React.StrictMode><App/></React.StrictMode>);
