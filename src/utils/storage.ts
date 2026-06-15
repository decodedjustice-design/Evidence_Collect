import { seedAllegations, seedCommunications, seedEvidence, seedIssues, seedPeople, seedRecords, seedTimeline } from '../data/seed';
import type { Allegation, CommunicationLog, EvidenceItem, Issue, Packet, Person, RecordsRequest, TimelineEvent } from '../types/models';
const key='dcyf-binder-v1';
export interface BinderData{ evidence:EvidenceItem[]; people:Person[]; timeline:TimelineEvent[]; issues:Issue[]; allegations:Allegation[]; communications:CommunicationLog[]; records:RecordsRequest[]; packets:Packet[]; }
export const initialData: BinderData={evidence:seedEvidence,people:seedPeople,timeline:seedTimeline,issues:seedIssues,allegations:seedAllegations,communications:seedCommunications,records:seedRecords,packets:[]};
export function loadData(): BinderData{ try{const raw=localStorage.getItem(key); return raw?{...initialData,...JSON.parse(raw)}:initialData;}catch{return initialData;} }
export function saveData(data: BinderData){ localStorage.setItem(key, JSON.stringify(data)); }
export function nextExhibitId(items: EvidenceItem[]){ const max=items.reduce((n,i)=>Math.max(n, Number(i.exhibitId.replace('EX-',''))||0),0)+1; return `EX-${String(max).padStart(4,'0')}`; }
export const bytes=(n:number)=> n>1048576?`${(n/1048576).toFixed(1)} MB`: n>1024?`${(n/1024).toFixed(1)} KB`:`${n} B`;
