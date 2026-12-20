import logging, os, sys
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from src.core.documents import load, SUPPORTED, DocumentError
from src.core.assignment import AssignmentError
from src.core.export import create_draw
from src.core.state import folder, load as load_state, save as save_state
from src.version import __version__

BG='#10251E'; PANEL='#18372B'; ALT='#214535'; GOLD='#D8B56D'; FG='#F4F1E8'; MUTED='#B8C5BB'
INPUT_BG='#FFFDF7'; INPUT_FG='#18352B'; INPUT_SELECT='#B7CDBE'

class App(tk.Tk):
 def __init__(self):
  super().__init__(); self.title(f'Secret Santa Organizer {__version__}'); self.geometry('1000x700'); self.minsize(850,580); self.configure(bg=BG)
  # Load multiple icon resolutions so Windows can select the closest size.
  try:
   if hasattr(sys, '_MEIPASS'):
    asset_dir = Path(sys._MEIPASS) / 'assets'
   else:
    asset_dir = Path(__file__).resolve().parent.parent / 'assets'
   sizes = (16, 24, 32, 48, 64, 128, 256)
   self._icon_images = [
    tk.PhotoImage(file=str(asset_dir / f'santa_icon_{size}.png'))
    for size in sizes
   ]
   self.iconphoto(True, *self._icon_images)
  except Exception:
   logging.exception('Could not load application icons.')
  self.docs=[]; self.rules=[]; self.out=Path.home()/'Documents'/'Secret Santa Draws'
  self.log=logging.getLogger('Santa'); self.log.setLevel(logging.INFO)
  if not self.log.handlers:
   h=logging.FileHandler(folder()/'diagnostic.log',encoding='utf-8'); h.setFormatter(logging.Formatter('%(asctime)s | %(levelname)s | %(message)s')); self.log.addHandler(h)
  self.style(); self.build(); self.refresh_people(); self.refresh_rules(); self.status.set('Ready. Import participant documents to begin.')
 def style(self):
  s=ttk.Style(self); s.theme_use('clam'); s.configure('.',font=('Segoe UI',10),background=BG,foreground=FG)
  s.configure('TFrame',background=BG); s.configure('Panel.TFrame',background=PANEL); s.configure('TLabel',background=BG,foreground=FG)
  s.configure('Muted.TLabel',background=BG,foreground=MUTED); s.configure('Title.TLabel',background=BG,foreground=GOLD,font=('Segoe UI Semibold',22))
  s.configure('Head.TLabel',background=PANEL,foreground=GOLD,font=('Segoe UI Semibold',12)); s.configure('TButton',background=ALT,foreground=FG,padding=(12,8),borderwidth=0)
  s.map('TButton',background=[('active','#315D45')]); s.configure('Gold.TButton',background=GOLD,foreground='#18251D',font=('Segoe UI Semibold',10))
  s.configure('TNotebook',background=BG,borderwidth=0); s.configure('TNotebook.Tab',background=PANEL,foreground=FG,padding=(18,10)); s.map('TNotebook.Tab',background=[('selected',ALT)],foreground=[('selected',GOLD)])
  s.configure('Treeview',background='#142D23',fieldbackground='#142D23',foreground=FG,rowheight=29,borderwidth=0); s.configure('Treeview.Heading',background=ALT,foreground=GOLD,font=('Segoe UI Semibold',9)); s.map('Treeview',background=[('selected','#41664E')])
  # High-contrast editable fields: dark text on a warm light surface.
  s.configure('TEntry',fieldbackground=INPUT_BG,foreground=INPUT_FG)
  s.map('TEntry',fieldbackground=[('disabled','#E8E5DC'),('readonly',INPUT_BG)],foreground=[('disabled','#65736A'),('readonly',INPUT_FG)])
  s.configure('TCombobox',fieldbackground=INPUT_BG,background=INPUT_BG,foreground=INPUT_FG,arrowcolor=INPUT_FG)
  s.map('TCombobox',fieldbackground=[('readonly',INPUT_BG),('focus',INPUT_BG)],foreground=[('readonly',INPUT_FG),('focus',INPUT_FG)],selectbackground=[('readonly',INPUT_SELECT)],selectforeground=[('readonly',INPUT_FG)])
 def build(self):
  head=ttk.Frame(self,padding=(24,18,24,10)); head.pack(fill='x'); ttk.Label(head,text=f'SECRET SANTA  •  v{__version__}',style='Title.TLabel').pack(anchor='w'); ttk.Label(head,text='Private document draw • One document per participant',style='Muted.TLabel').pack(anchor='w')
  self.tabs=ttk.Notebook(self); self.tabs.pack(fill='both',expand=True,padx=22,pady=8)
  self.home=ttk.Frame(self.tabs,padding=18); self.people=ttk.Frame(self.tabs,padding=18); self.excl=ttk.Frame(self.tabs,padding=18); self.settings=ttk.Frame(self.tabs,padding=18)
  for frame,label in [(self.home,'Dashboard'),(self.people,'Participants'),(self.excl,'Exclusions'),(self.settings,'Settings')]: self.tabs.add(frame,text=label)
  self.build_home(); self.build_people(); self.build_exclusions(); self.build_settings()
  foot=ttk.Frame(self,padding=(22,0,22,12)); foot.pack(fill='x'); self.status=tk.StringVar(); ttk.Label(foot,textvariable=self.status,style='Muted.TLabel').pack(anchor='w')
 def build_home(self):
  box=ttk.Frame(self.home,style='Panel.TFrame',padding=22); box.pack(fill='x'); ttk.Label(box,text='The draw',style='Head.TLabel').pack(anchor='w')
  ttk.Label(box,text='Import each person’s preference document. The filename becomes the participant name; edit names in the Participants tab.',background=PANEL,foreground=FG,wraplength=820).pack(anchor='w',pady=12)
  row=ttk.Frame(box,style='Panel.TFrame'); row.pack(anchor='w'); ttk.Button(row,text='Add documents',command=self.add_files,style='Gold.TButton').pack(side='left',padx=(0,8)); ttk.Button(row,text='Add folder',command=self.add_folder).pack(side='left')
  self.count=tk.StringVar(); ttk.Label(box,textvariable=self.count,background=PANEL,foreground=GOLD,font=('Segoe UI Semibold',12)).pack(anchor='w',pady=16)
  rules=ttk.Frame(self.home,style='Panel.TFrame',padding=22); rules.pack(fill='x',pady=14); ttk.Label(rules,text='Draw rules',style='Head.TLabel').pack(anchor='w')
  for t in ['• Everyone receives one other person’s document.','• Every source document is used exactly once; self-assignment is prohibited.','• Exclusions can be one-way or mutual.','• The app does not display or log the assignment mapping.','• Each draw is saved in its own new folder.']:
   ttk.Label(rules,text=t,background=PANEL,foreground=FG).pack(anchor='w',pady=3)
  row=ttk.Frame(self.home); row.pack(fill='x',pady=8); ttk.Button(row,text='Generate Secret Santa Draw',command=self.make_draw,style='Gold.TButton').pack(side='left'); self.result=tk.StringVar(value='No draw generated yet.'); ttk.Label(row,textvariable=self.result,style='Muted.TLabel').pack(side='left',padx=14)
 def build_people(self):
  ttk.Label(self.people,text='Imported documents',style='Head.TLabel').pack(anchor='w'); ttk.Label(self.people,text='Double-click a participant name to edit it. Original files are never modified.',style='Muted.TLabel').pack(anchor='w',pady=8)
  self.pt=ttk.Treeview(self.people,columns=('name','file','chars'),show='headings');
  for c,l,w in [('name','Participant',210),('file','Source document',480),('chars','Extracted characters',160)]: self.pt.heading(c,text=l); self.pt.column(c,width=w)
  self.pt.pack(fill='both',expand=True); self.pt.bind('<Double-1>',self.edit_name)
  row=ttk.Frame(self.people); row.pack(anchor='w',pady=12); ttk.Button(row,text='Add documents',command=self.add_files).pack(side='left'); ttk.Button(row,text='Remove selected',command=self.remove_people).pack(side='left',padx=8)
 def build_exclusions(self):
  ttk.Label(self.excl,text='Exclusion rules',style='Head.TLabel').pack(anchor='w'); ttk.Label(self.excl,text='Recipient = person who must not receive the document belonging to the selected participant.',style='Muted.TLabel').pack(anchor='w',pady=8)
  form=ttk.Frame(self.excl,style='Panel.TFrame',padding=16); form.pack(fill='x'); ttk.Label(form,text='Recipient',background=PANEL).grid(row=0,column=0,sticky='w',padx=5); ttk.Label(form,text='Cannot receive document belonging to',background=PANEL).grid(row=0,column=1,sticky='w',padx=5)
  self.rec=tk.StringVar(); self.owner=tk.StringVar(); self.rc=ttk.Combobox(form,textvariable=self.rec,state='readonly',width=26); self.oc=ttk.Combobox(form,textvariable=self.owner,state='readonly',width=30); self.rc.grid(row=1,column=0,padx=5,pady=8); self.oc.grid(row=1,column=1,padx=5,pady=8)
  self.mutual=tk.BooleanVar(); ttk.Checkbutton(form,text='Make this exclusion mutual (both directions)',variable=self.mutual).grid(row=2,column=0,columnspan=2,sticky='w',padx=5)
  ttk.Button(form,text='Add exclusion',command=self.add_rule,style='Gold.TButton').grid(row=1,column=2,padx=10)
  self.rt=ttk.Treeview(self.excl,columns=('recipient','owner','mode'),show='headings',height=10)
  for c,l,w in [('recipient','Recipient',250),('owner','Blocked document owner',300),('mode','Rule',140)]: self.rt.heading(c,text=l); self.rt.column(c,width=w)
  self.rt.pack(fill='both',expand=True,pady=14); ttk.Button(self.excl,text='Remove selected rule',command=self.remove_rule).pack(anchor='w')
 def build_settings(self):
  ttk.Label(self.settings,text='Output and diagnostics',style='Head.TLabel').pack(anchor='w'); p=ttk.Frame(self.settings,style='Panel.TFrame',padding=18); p.pack(fill='x',pady=12)
  ttk.Label(p,text='Draw output folder',background=PANEL).pack(anchor='w'); self.outvar=tk.StringVar(value=str(self.out)); row=ttk.Frame(p,style='Panel.TFrame'); row.pack(fill='x',pady=8)
  path_entry=tk.Entry(row,textvariable=self.outvar,bg=INPUT_BG,fg=INPUT_FG,insertbackground=INPUT_FG,selectbackground=INPUT_SELECT,selectforeground=INPUT_FG,relief='solid',bd=1,highlightthickness=1,highlightbackground='#AAB9AD',highlightcolor=GOLD)
  path_entry.pack(side='left',fill='x',expand=True,padx=(0,8),ipady=3); ttk.Button(row,text='Browse',command=self.choose_out).pack(side='left')
  ttk.Label(p,text=f'Diagnostic log: {folder()/"diagnostic.log"}',background=PANEL,foreground=MUTED,wraplength=820).pack(anchor='w',pady=8); ttk.Label(p,text='Technical status only. No assignment relationships or document contents are logged.',background=PANEL,foreground=FG).pack(anchor='w')
 def refresh_people(self):
  for i in self.pt.get_children(): self.pt.delete(i)
  for i,d in enumerate(self.docs): self.pt.insert('','end',iid=str(i),values=(d.name,d.path.name,f'{d.characters:,}'))
  self.count.set(f'{len(self.docs)} participant(s) imported'); names=[d.name for d in self.docs]; self.rc['values']=names; self.oc['values']=names
  if names and self.rec.get() not in names: self.rec.set(names[0])
  if names and self.owner.get() not in names: self.owner.set(names[1] if len(names)>1 else names[0])
 def refresh_rules(self):
  for i in self.rt.get_children(): self.rt.delete(i)
  for i,(r,o,m) in enumerate(self.rules): self.rt.insert('','end',iid=str(i),values=(r,o,'Mutual' if m else 'One-way'))
 def add_files(self):
  paths=filedialog.askopenfilenames(filetypes=[('Supported documents','*.txt *.md *.docx *.pdf *.rtf *.odt'),('All files','*.*')]); self.import_paths(paths)
 def add_folder(self):
  f=filedialog.askdirectory()
  if f: self.import_paths([str(p) for p in Path(f).iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED])
 def import_paths(self,paths):
  existing={d.path.resolve() for d in self.docs}; added=0; errors=[]
  for p in paths:
   p=Path(p)
   if p.resolve() in existing: continue
   try: self.docs.append(load(p)); existing.add(p.resolve()); added+=1
   except DocumentError as e: errors.append(str(e))
  self.log.info('Import completed: %d added; %d rejected.',added,len(errors)); self.refresh_people(); self.status.set(f'Imported {added} document(s).')
  if errors: messagebox.showwarning('Some documents were not imported','\n\n'.join(errors[:10]))
 def edit_name(self,event):
  item=self.pt.identify_row(event.y)
  if not item or self.pt.identify_column(event.x)!='#1': return
  i=int(item); old=self.docs[i].name; new=simpledialog.askstring('Edit participant name','Participant name:',initialvalue=old,parent=self)
  if new is None: return
  new=new.strip()
  if not new or any(j!=i and d.name.casefold()==new.casefold() for j,d in enumerate(self.docs)): messagebox.showerror('Invalid name','Name must be nonblank and unique.'); return
  self.docs[i].name=new; self.rules=[(new if r==old else r,new if o==old else o,m) for r,o,m in self.rules]; self.refresh_people(); self.refresh_rules()
 def remove_people(self):
  ids=sorted((int(x) for x in self.pt.selection()),reverse=True); gone={self.docs[i].name for i in ids}
  for i in ids: self.docs.pop(i)
  self.rules=[x for x in self.rules if x[0] not in gone and x[1] not in gone]; self.refresh_people(); self.refresh_rules()
 def add_rule(self):
  r,o=self.rec.get(),self.owner.get()
  if not r or not o or r==o: messagebox.showerror('Choose two participants','Select two different participants.'); return
  rule=(r,o,bool(self.mutual.get()))
  if rule in self.rules: messagebox.showinfo('Already listed','That exact rule already exists.'); return
  self.rules.append(rule); self.refresh_rules()
 def remove_rule(self):
  for i in sorted((int(x) for x in self.rt.selection()),reverse=True): self.rules.pop(i)
  self.refresh_rules()
 def choose_out(self):
  f=filedialog.askdirectory(initialdir=self.outvar.get())
  if f: self.outvar.set(f)
 def make_draw(self):
  if len(self.docs)<2: messagebox.showerror('Not enough participants','Import at least two documents.'); return
  if len({d.name.casefold() for d in self.docs})!=len(self.docs): messagebox.showerror('Duplicate names','Participant names must be unique.'); return
  try:
   key,used=load_state(); dest,fp=create_draw(self.docs,self.rules,self.outvar.get(),used,key); used.add(fp); save_state(key,used)
  except (AssignmentError,ValueError,RuntimeError,OSError) as e:
   self.log.warning('Draw failed: %s',type(e).__name__); messagebox.showerror('Draw could not be completed',str(e)); return
  self.log.info('Draw completed: %d output files.',len(self.docs)); self.result.set(f'Created {len(self.docs)} files in {dest.name}'); self.status.set('Draw completed. Assignment details were not displayed or logged.')
  if messagebox.askyesno('Draw complete',f'Created {len(self.docs)} text files.\n\nOutput folder:\n{dest}\n\nOpen the output folder?'): os.startfile(str(dest))

if __name__=='__main__':
 if os.name == 'nt':
  try:
   import ctypes
   ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
    'SecretSantaOrganizer.Desktop.1'
   )
  except Exception:
   logging.exception('Could not set Windows application identity.')
 App().mainloop()
