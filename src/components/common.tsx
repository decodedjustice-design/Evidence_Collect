import type { ReactNode } from 'react';
export function StatusBadge({children}:{children:ReactNode}){return <span className="inline-flex rounded-full border border-line bg-soft px-2 py-1 text-xs font-medium text-calm">{children}</span>}
export function ExhibitBadge({id}:{id:string}){return <span className="rounded bg-ink px-2 py-1 font-mono text-xs text-white">{id}</span>}
export function DashboardCard({title,children}:{title:string;children:ReactNode}){return <section className="print-card rounded-xl border border-line bg-white p-4 shadow-sm"><h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-muted">{title}</h2>{children}</section>}
export function SearchBar({value,onChange,placeholder='Search records'}:{value:string;onChange:(v:string)=>void;placeholder?:string}){return <input className="w-full rounded-lg border border-line bg-white px-3 py-2" value={value} onChange={e=>onChange(e.target.value)} placeholder={placeholder}/>}
export function FilterBar({children}:{children:ReactNode}){return <div className="no-print flex flex-wrap gap-2 rounded-xl border border-line bg-white p-3">{children}</div>}
export const Field=({label,value}:{label:string;value:ReactNode})=><p><span className="font-medium text-muted">{label}: </span>{value}</p>;
