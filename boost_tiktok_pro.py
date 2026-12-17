import csv, json, os, tkinter as tk, webbrowser, threading, urllib.request, urllib.error
from tkinter import ttk, filedialog, messagebox

HERE = os.path.dirname(os.path.abspath(__file__))
# Store settings in the user's writable profile, not beside the EXE (which may be read-only).
APP_HOME = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "BoostTikTokPro")
os.makedirs(APP_HOME, exist_ok=True)
DATA = os.path.join(APP_HOME, "campaign_data.json")
DEFAULT = {"url":"","goal":5000,"target_views":5000,"target_likes":1000,"views_recorded":0,"likes_recorded":0,"people":[],"message":"Hey! If you'd like, check out my TikTok video: {url}"}

BG="#10131d"; PANEL="#191f2d"; PANEL2="#222a3b"; TEXT="#f4f6fb"; MUTED="#aab3c5"
PINK="#ff3b75"; CYAN="#25d9e6"; GREEN="#37d996"; BORDER="#30394c"

def load():
    try:
        with open(DATA,encoding="utf-8") as f: return {**DEFAULT, **json.load(f)}
    except Exception: return DEFAULT.copy()

def save(d):
    with open(DATA,"w",encoding="utf-8") as f: json.dump(d,f,indent=2,ensure_ascii=False)

class App:
    def __init__(self, root):
        self.root=root; self.d=load(); self.queue_index=0; self.running=False
        root.title("BOOST TIKTOK PRO")
        root.geometry("1000x820"); root.minsize(800,650); root.configure(bg=BG)
        self.style=ttk.Style()
        try: self.style.theme_use("clam")
        except: pass
        self.style.configure("Treeview", background=PANEL, foreground=TEXT, fieldbackground=PANEL,
                             rowheight=29, borderwidth=0, font=("Segoe UI",10))
        self.style.configure("Treeview.Heading", background=PANEL2, foreground=CYAN,
                             relief="flat", font=("Segoe UI",10,"bold"))
        self.style.map("Treeview", background=[("selected","#39445c")])
        self.build(); self.refresh()

    def label(self,parent,text,size=10,bold=False,color=TEXT):
        return tk.Label(parent,text=text,bg=parent.cget("bg"),fg=color,
                        font=("Segoe UI",size,"bold" if bold else "normal"))

    def button(self,parent,text,command,bg=PINK,fg="white",width=None):
        return tk.Button(parent,text=text,command=command,bg=bg,fg=fg,
                         activebackground=CYAN,activeforeground="#081018",
                         relief="flat",bd=0,cursor="hand2",font=("Segoe UI",10,"bold"),
                         padx=14,pady=9,width=width)

    def build(self):
        head=tk.Frame(self.root,bg=BG); head.pack(fill="x",padx=22,pady=(18,10))
        tk.Label(head,text="BOOST",bg=BG,fg=TEXT,font=("Segoe UI",25,"bold")).pack(side="left")
        tk.Label(head,text=" TIKTOK PRO",bg=BG,fg=PINK,font=("Segoe UI",25,"bold")).pack(side="left")
        tk.Label(head,text="CAMPAIGN CONTROL CENTER",bg=BG,fg=MUTED,font=("Segoe UI",9,"bold")).pack(side="right",pady=14)

        link=self.panel("CAMPAIGN SETUP")
        self.url=tk.StringVar(value=self.d["url"])
        self.entry(link,self.url,"TikTok video URL")
        row=tk.Frame(link,bg=PANEL); row.pack(fill="x",pady=(9,0))
        self.label(row,"TARGET PARTICIPANTS",9,True,MUTED).pack(side="left")
        self.goal=tk.StringVar(value=str(self.d["goal"]))
        tk.Entry(row,textvariable=self.goal,bg=PANEL2,fg=TEXT,insertbackground=TEXT,
                 relief="flat",font=("Segoe UI",11),width=10).pack(side="left",padx=10,ipady=6)
        self.button(row,"SAVE SETUP",self.save_setup,bg=CYAN,fg="#081018").pack(side="left",padx=4)
        self.button(row,"OPEN VIDEO",self.open_video,bg=PANEL2).pack(side="left",padx=4)
        self.button(row,"CHECK GLOBAL LINK",self.check_link,bg=PINK).pack(side="left",padx=4)

        metrics=self.panel("VIEWS & LIKES TARGETS / MANUAL RESULTS")
        mrow=tk.Frame(metrics,bg=PANEL); mrow.pack(fill="x")
        self.target_views=tk.StringVar(value=str(self.d.get("target_views",5000)))
        self.target_likes=tk.StringVar(value=str(self.d.get("target_likes",1000)))
        self.views_recorded=tk.StringVar(value=str(self.d.get("views_recorded",0)))
        self.likes_recorded=tk.StringVar(value=str(self.d.get("likes_recorded",0)))
        for caption,var in (("TARGET VIEWS",self.target_views),("TARGET LIKES",self.target_likes),("VIEWS RECORDED",self.views_recorded),("LIKES RECORDED",self.likes_recorded)):
            cell=tk.Frame(mrow,bg=PANEL); cell.pack(side="left",fill="x",expand=True,padx=(0,8))
            self.label(cell,caption,8,True,MUTED).pack(anchor="w")
            tk.Entry(cell,textvariable=var,bg=PANEL2,fg=TEXT,insertbackground=TEXT,relief="flat",font=("Segoe UI",11)).pack(fill="x",ipady=6,pady=(4,0))
        self.button(metrics,"UPDATE COUNTS",self.update_counts,bg=CYAN,fg="#081018").pack(anchor="e",pady=(9,0))
        self.views_progress=tk.Label(metrics,text="VIEWS 0 / 5,000 (0%)",bg=PANEL,fg=TEXT,font=("Segoe UI",9,"bold")); self.views_progress.pack(anchor="w",pady=(7,2))
        self.views_bar=ttk.Progressbar(metrics,maximum=100,mode="determinate"); self.views_bar.pack(fill="x")
        self.likes_progress=tk.Label(metrics,text="LIKES 0 / 1,000 (0%)",bg=PANEL,fg=TEXT,font=("Segoe UI",9,"bold")); self.likes_progress.pack(anchor="w",pady=(7,2))
        self.likes_bar=ttk.Progressbar(metrics,maximum=100,mode="determinate"); self.likes_bar.pack(fill="x")

        stats=tk.Frame(self.root,bg=BG); stats.pack(fill="x",padx=22,pady=8)
        self.stat_cards=[]
        for title in ("PARTICIPANTS","INVITATIONS MARKED SENT","ENGAGED (MANUAL)"):
            card=tk.Frame(stats,bg=PANEL,highlightthickness=1,highlightbackground=BORDER)
            card.pack(side="left",fill="both",expand=True,padx=(0,8),ipady=10)
            tk.Label(card,text=title,bg=PANEL,fg=MUTED,font=("Segoe UI",8,"bold")).pack(pady=(9,2))
            val=tk.Label(card,text="0",bg=PANEL,fg=CYAN,font=("Segoe UI",20,"bold")); val.pack()
            self.stat_cards.append(val)

        people=self.panel("PARTICIPANT LIST")
        bar=tk.Frame(people,bg=PANEL); bar.pack(fill="x",pady=(0,8))
        self.button(bar,"IMPORT CSV",self.import_csv,bg=PANEL2).pack(side="left",padx=(0,6))
        self.button(bar,"ADD PERSON",self.add_person,bg=PANEL2).pack(side="left",padx=6)
        self.button(bar,"REMOVE SELECTED",self.remove,bg=PANEL2).pack(side="left",padx=6)
        self.tree=ttk.Treeview(people,columns=("person","status"),show="headings",height=8)
        self.tree.heading("person",text="TIKTOK USERNAME / PARTICIPANT")
        self.tree.heading("status",text="CAMPAIGN STATUS")
        self.tree.column("person",width=470); self.tree.column("status",width=250)
        self.tree.pack(fill="both",expand=True)

        msg=self.panel("INVITATION MESSAGE")
        self.message=tk.Text(msg,height=3,bg=PANEL2,fg=TEXT,insertbackground=TEXT,
                             relief="flat",font=("Segoe UI",10),wrap="word")
        self.message.pack(fill="x")
        self.message.insert("1.0",self.d["message"])
        row=tk.Frame(msg,bg=PANEL); row.pack(fill="x",pady=(8,0))
        self.button(row,"COPY INVITATION",self.copy_invite,bg=PANEL2).pack(side="left")
        self.button(row,"MARK SELECTED INVITED",self.mark_invited,bg=PANEL2).pack(side="left",padx=8)
        self.button(row,"MARK SELECTED ENGAGED",self.mark_engaged,bg=PANEL2).pack(side="left")

        # Fixed, prominent action bar near the top of the window.
        start=tk.Frame(self.root,bg=BG)
        start.pack(fill="x",padx=22,pady=(4,8),before=link)
        self.start_btn=self.button(start,"🚀  START BOOST NOW",self.start_campaign,bg=PINK)
        self.start_btn.pack(side="left",fill="x",expand=True,ipady=8)
        self.button(start,"STOP",self.stop_campaign,bg=PANEL2,width=10).pack(side="left",padx=(8,0),ipady=8)
        self.status=tk.Label(self.root,text="READY • Paste your TikTok URL, set a target, then press START BOOST NOW.",
                             bg=BG,fg=CYAN,font=("Segoe UI",9,"bold"),anchor="w")
        self.status.pack(fill="x",padx=24,pady=(2,0),before=link)
        tk.Label(self.root,text="START BOOST opens your real TikTok video and begins the guided invitation workflow. "
                 "It does not send TikTok DMs, control accounts, or create/guarantee views, likes, or followers. "
                 "Offline people cannot receive or watch until they reconnect.",
                 bg=BG,fg=MUTED,wraplength=900,justify="left",font=("Segoe UI",8)).pack(fill="x",padx=24,pady=(7,14))

    def panel(self,title):
        f=tk.Frame(self.root,bg=PANEL,highlightthickness=1,highlightbackground=BORDER)
        f.pack(fill="x",padx=22,pady=6,ipadx=14,ipady=12)
        tk.Label(f,text=title,bg=PANEL,fg=CYAN,font=("Segoe UI",10,"bold")).pack(anchor="w",pady=(0,9))
        return f

    def entry(self,parent,var,caption):
        self.label(parent,caption,9,True,MUTED).pack(anchor="w")
        tk.Entry(parent,textvariable=var,bg=PANEL2,fg=TEXT,insertbackground=TEXT,
                 relief="flat",font=("Segoe UI",11)).pack(fill="x",ipady=7,pady=(4,0))


    def check_link(self):
        if not self.save_setup():
            return
        url = self.d["url"]
        if not url:
            messagebox.showwarning("Missing link", "Paste a public TikTok video URL first.")
            return
        self.status.config(text="CHECKING PUBLIC LINK REACHABILITY…", fg=CYAN)
        self.root.update_idletasks()

        def worker():
            result = None
            detail = ""
            try:
                req = urllib.request.Request(
                    url,
                    headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"},
                    method="GET"
                )
                with urllib.request.urlopen(req, timeout=12) as response:
                    result = response.status
                    detail = response.geturl()
            except urllib.error.HTTPError as e:
                result = e.code
                detail = str(e)
            except Exception as e:
                detail = str(e)

            def finish():
                if result is not None and 200 <= result < 400:
                    self.status.config(text=f"LINK REACHABLE • HTTP {result} • TikTok may still require login or region access", fg=GREEN)
                    messagebox.showinfo(
                        "Link check",
                        f"The URL responded with HTTP {result}.\\n\\n"
                        "This confirms the link endpoint responded, not that every person can view it. "
                        "TikTok may require login, apply age/region restrictions, or change availability.\\n\\n"
                        f"Resolved address: {detail}"
                    )
                elif result is not None:
                    self.status.config(text=f"LINK RESPONSE: HTTP {result}", fg=PINK)
                    messagebox.showwarning("Link check", f"TikTok returned HTTP {result}.\\n{detail}")
                else:
                    self.status.config(text="LINK CHECK FAILED • NETWORK OR ACCESS ISSUE", fg=PINK)
                    messagebox.showwarning(
                        "Link check",
                        "Could not verify the link from this computer. Check your internet connection "
                        "or try opening the URL in your browser.\\n\\n" + detail
                    )
            self.root.after(0, finish)

        threading.Thread(target=worker, daemon=True).start()

    def save_setup(self):
        url=self.url.get().strip()
        if url and not url.startswith(("https://", "http://")):
            url="https://"+url
        if url:
            from urllib.parse import urlparse
            parsed=urlparse(url)
            host=(parsed.netloc or "").lower()
            if parsed.scheme not in ("https", "http") or not (host == "tiktok.com" or host.endswith(".tiktok.com")):
                messagebox.showerror("Invalid URL", "Paste a TikTok video link, such as https://www.tiktok.com/@name/video/123...")
                return False
        try:
            goal=int(self.goal.get())
            tv=int(self.target_views.get()); tl=int(self.target_likes.get())
            vr=int(self.views_recorded.get()); lr=int(self.likes_recorded.get())
            if min(goal,tv,tl,vr,lr)<0: raise ValueError()
        except Exception:
            messagebox.showerror("Invalid settings", "Enter whole numbers 0 or greater for participant, view and like targets and recorded counts.")
            return False
        self.d.update(url=url, goal=goal, target_views=tv, target_likes=tl,
                      views_recorded=vr, likes_recorded=lr,
                      message=self.message.get("1.0","end").strip())
        self.url.set(url)
        self.persist()
        self.status.config(text="SETTINGS SAVED ON THIS PC", fg=GREEN)
        return True

    def update_counts(self):
        try:
            tv,tl,vr,lr=(int(v.get()) for v in (self.target_views,self.target_likes,self.views_recorded,self.likes_recorded))
            if min(tv,tl,vr,lr)<0: raise ValueError()
        except Exception:
            messagebox.showerror("Invalid counts","Enter whole numbers 0 or greater for all four counts."); return False
        self.d.update(target_views=tv,target_likes=tl,views_recorded=vr,likes_recorded=lr)
        self.persist()
        self.status.config(text="COUNTS UPDATED • RESULTS ARE MANUALLY ENTERED, NOT LIVE TIKTOK DATA",fg=GREEN)
        return True

    def update_metric_display(self):
        tv=max(0,int(self.d.get("target_views",5000))); tl=max(0,int(self.d.get("target_likes",1000)))
        vr=max(0,int(self.d.get("views_recorded",0))); lr=max(0,int(self.d.get("likes_recorded",0)))
        vp=min(100,vr/tv*100) if tv else 0; lp=min(100,lr/tl*100) if tl else 0
        self.views_progress.config(text=f"VIEWS {vr:,} / {tv:,} ({vp:.1f}%)")
        self.likes_progress.config(text=f"LIKES {lr:,} / {tl:,} ({lp:.1f}%)")
        self.views_bar["value"]=vp; self.likes_bar["value"]=lp

    def persist(self):
        self.d["message"]=self.message.get("1.0","end").strip()
        save(self.d); self.refresh()
        if hasattr(self,"views_progress"): self.update_metric_display()

    def open_video(self):
        if not self.save_setup(): return
        if not self.d["url"]: messagebox.showwarning("Missing link","Paste a TikTok video URL first."); return
        webbrowser.open(self.d["url"])

    def import_csv(self):
        path=filedialog.askopenfilename(filetypes=[("CSV files","*.csv"),("All files","*.*")])
        if not path:return
        n=0
        try:
            with open(path,encoding="utf-8-sig",newline="") as f:
                for row in csv.reader(f):
                    if not row: continue
                    name=row[0].strip()
                    if not name or name.lower() in ("username","tiktok_username","name","participant"): continue
                    if not any(p["name"].casefold()==name.casefold() for p in self.d["people"]):
                        self.d["people"].append({"name":name,"status":"Not invited"}); n+=1
        except Exception as e: messagebox.showerror("Import error",str(e)); return
        self.persist(); self.status.config(text=f"IMPORTED {n} PARTICIPANTS",fg=GREEN)

    def add_person(self):
        win=tk.Toplevel(self.root); win.configure(bg=PANEL); win.title("Add participant"); win.geometry("350x130")
        tk.Label(win,text="Participant username",bg=PANEL,fg=TEXT).pack(pady=(16,6))
        e=tk.Entry(win,bg=PANEL2,fg=TEXT,insertbackground=TEXT); e.pack(fill="x",padx=18)
        def add():
            name=e.get().strip()
            if name and not any(p["name"].casefold()==name.casefold() for p in self.d["people"]):
                self.d["people"].append({"name":name,"status":"Not invited"}); self.persist()
            win.destroy()
        self.button(win,"ADD",add,bg=CYAN,fg="#081018").pack(pady=12)

    def selected(self):
        s=self.tree.selection()
        return int(s[0]) if s else None

    def remove(self):
        i=self.selected()
        if i is not None: self.d["people"].pop(i); self.persist()

    def mark_invited(self):
        i=self.selected()
        if i is None: messagebox.showinfo("Select a person","Select a participant first."); return
        self.d["people"][i]["status"]="Invited (manual)"; self.persist()

    def mark_engaged(self):
        i=self.selected()
        if i is None: messagebox.showinfo("Select a person","Select a participant first."); return
        self.d["people"][i]["status"]="Engaged (verified manually)"; self.persist()

    def copy_invite(self):
        if not self.save_setup(): return
        if not self.d["url"]: messagebox.showwarning("Missing link","Save a TikTok URL first."); return
        text=self.message.get("1.0","end").strip().replace("{url}",self.d["url"])
        self.root.clipboard_clear(); self.root.clipboard_append(text); self.root.update()
        self.status.config(text="INVITATION COPIED • SHARE MANUALLY WITH CONSENTING PARTICIPANTS",fg=GREEN)

    def start_campaign(self):
        if not self.save_setup(): return
        if not self.d["url"]:
            messagebox.showwarning("Missing link", "Paste a TikTok video URL, then click SAVE SETUP or START BOOST NOW.")
            return
        if not self.update_counts(): return
        tv=self.d["target_views"]; tl=self.d["target_likes"]
        vr=self.d["views_recorded"]; lr=self.d["likes_recorded"]
        vp=min(100, vr/tv*100) if tv else 0
        lp=min(100, lr/tl*100) if tl else 0
        self.status.config(text=f"CAMPAIGN OPENED • VIEW TARGET {tv:,} • LIKE TARGET {tl:,} • MANUAL RESULT TRACKING", fg=GREEN)
        webbrowser.open(self.d["url"])
        messagebox.showinfo("BOOST CAMPAIGN",
            f"YOUR TARGETS\n\nViews: {vr:,} / {tv:,} ({vp:.1f}%)\n"
            f"Likes: {lr:,} / {tl:,} ({lp:.1f}%)\n\n"
            "The target amounts are saved and shown in the progress bars. Recorded counts must be updated manually; this app cannot create, fetch, or guarantee TikTok views or likes.")
        if self.d["people"]:
            self.running=True; self.queue_index=0
            self.show_next()
        else:
            self.status.config(text="VIDEO OPENED • ADD PARTICIPANTS IF YOU WANT TO USE THE MANUAL INVITATION QUEUE", fg=CYAN)

    def show_next(self):
        if not self.running:return
        while self.queue_index < len(self.d["people"]) and self.d["people"][self.queue_index]["status"] != "Not invited":
            self.queue_index += 1
        if self.queue_index >= len(self.d["people"]):
            self.running=False
            self.status.config(text="QUEUE COMPLETE • MARKS REFLECT MANUAL TRACKING ONLY",fg=CYAN)
            messagebox.showinfo("Campaign queue","No more unmarked participants. This app has not sent TikTok messages."); return
        p=self.d["people"][self.queue_index]
        invite=self.message.get("1.0","end").strip().replace("{url}",self.d["url"])
        self.root.clipboard_clear(); self.root.clipboard_append(invite); self.root.update()
        self.status.config(text=f"READY FOR {p['name']} • INVITATION COPIED — SEND MANUALLY IN TIKTOK",fg=CYAN)
        messagebox.showinfo("Next participant",
            f"Participant: {p['name']}\\n\\nInvitation copied to clipboard. Open TikTok and send it manually only if this person agreed to receive it.\\n\\nClick OK to move to the next participant.")
        self.queue_index += 1
        if self.running: self.root.after(100,self.show_next)

    def stop_campaign(self):
        self.running=False
        self.status.config(text="CAMPAIGN STOPPED",fg=PINK)

    def refresh(self):
        for x in self.tree.get_children(): self.tree.delete(x)
        for i,p in enumerate(self.d["people"]): self.tree.insert("","end",iid=str(i),values=(p["name"],p["status"]))
        people=len(self.d["people"])
        sent=sum(p["status"].startswith(("Invited","Engaged")) for p in self.d["people"])
        engaged=sum(p["status"].startswith("Engaged") for p in self.d["people"])
        for card,value in zip(self.stat_cards,(people,sent,engaged)): card.config(text=f"{value:,}")
        if hasattr(self,"views_progress"): self.update_metric_display()

if __name__=="__main__":
    root=tk.Tk(); App(root); root.mainloop()
