from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
from datetime import datetime
from pathlib import Path

from . import services
from .db import initialize


import utils.transport
import utils.session
class LoginDialog(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Inicio de Sesión - El Rey de las Sábanas")
        self.resizable(False, False)
        self.result = None
        if parent is not None:
            self.transient(parent)
        self.grab_set()
        self.configure(bg="#1e1e1e")
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Login.TEntry", font=("Segoe UI", 10), padding=(7, 6),
                        fieldbackground="#2d2d2d", foreground="#f3f3f3",
                        insertcolor="#ffffff", bordercolor="#555555", lightcolor="#555555",
                        darkcolor="#555555")
        style.configure("Login.Enter.TButton", font=("Segoe UI", 9), padding=(8, 7),
                        background="#a9564d", foreground="#ffffff", borderwidth=1,
                        relief="flat")
        style.map("Login.Enter.TButton", background=[("active", "#bd665b"), ("pressed", "#8e463e")])
        style.configure("Login.Cancel.TButton", font=("Segoe UI", 9), padding=(8, 7),
                        background="#4b4b4b", foreground="#ffffff", borderwidth=1,
                        relief="flat")
        style.map("Login.Cancel.TButton", background=[("active", "#5a5a5a"), ("pressed", "#3b3b3b")])

        style.configure("Login.Dark.TFrame", background="#1e1e1e")
        self.geometry("480x270")
        body = ttk.Frame(self, style="Login.Dark.TFrame", padding=12)
        body.grid(row=0, column=0, sticky="nsew")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=1)
        title = tk.Label(body, text="SISTEMA DE VENTAS E INVENTARIO",
                         bg="#1e1e1e", fg="#f5f5f5", font=("Segoe UI", 14, "bold"))
        title.grid(row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=(22, 27))

        tk.Label(body, text="Usuario:", bg="#1e1e1e", fg="#f2f2f2",
                 font=("Segoe UI", 9)).grid(row=1, column=0, sticky="w", padx=(0, 12), pady=5)
        self.username = ttk.Entry(body, style="Login.TEntry")
        self.username.grid(row=1, column=1, sticky="ew", pady=5)

        tk.Label(body, text="Contraseña:", bg="#1e1e1e", fg="#f2f2f2",
                 font=("Segoe UI", 9)).grid(row=2, column=0, sticky="w", padx=(0, 12), pady=5)
        self.password = ttk.Entry(body, style="Login.TEntry", show="•")
        self.password.grid(row=2, column=1, sticky="ew", pady=5)

        buttons = ttk.Frame(body, style="Login.Dark.TFrame")
        buttons.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(31, 0))
        buttons.columnconfigure(0, weight=1)
        buttons.columnconfigure(1, weight=1)
        ttk.Button(buttons, text="Ingresar al Sistema", style="Login.Enter.TButton",
                   command=self.login).grid(row=0, column=0, sticky="ew", padx=(0, 7))
        ttk.Button(buttons, text="Cancelar", style="Login.Cancel.TButton",
                   command=self.destroy).grid(row=0, column=1, sticky="ew", padx=(0, 1))
        self.bind("<Return>",lambda _e:self.login())
        self.bind("<Escape>",lambda _e:self.destroy())
        self.update_idletasks()
        x = max(0, (self.winfo_screenwidth() - self.winfo_width()) // 2)
        y = max(0, (self.winfo_screenheight() - self.winfo_height()) // 2)
        self.geometry(f"+{x}+{y}")
        self.username.focus_set()

    def login(self):
        user=services.authenticate(self.username.get(),self.password.get())
        if not user:
            messagebox.showerror("Acceso denegado","Usuario o contraseña incorrectos.",parent=self)
            return
        self.result=user
        self.destroy()


class DataDialog(tk.Toplevel):
    def __init__(self,parent,title,fields,values=None):
        super().__init__(parent)
        self.title(title); self.resizable(False,False); self.result=None
        self.transient(parent); self.grab_set()
        self.entries={}
        box=ttk.Frame(self,padding=18); box.grid(sticky="nsew")
        for row,(key,label,default) in enumerate(fields):
            ttk.Label(box,text=label).grid(row=row,column=0,sticky="w",padx=(0,12),pady=5)
            ent=ttk.Entry(box,width=38)
            ent.grid(row=row,column=1,sticky="ew",pady=5)
            ent.insert(0,(values or {}).get(key,default))
            self.entries[key]=ent
        buttons=ttk.Frame(box); buttons.grid(row=len(fields),column=0,columnspan=2,sticky="e",pady=(12,0))
        ttk.Button(buttons,text="Cancelar",command=self.destroy).pack(side="right",padx=(8,0))
        ttk.Button(buttons,text="Guardar",command=self.save).pack(side="right")
        self.bind("<Return>",lambda _e:self.save())
        if fields: self.entries[fields[0][0]].focus_set()

    def save(self):
        self.result={key:entry.get().strip() for key,entry in self.entries.items()}
        self.destroy()


class App(tk.Tk):
    def __init__(self,user):
        super().__init__()
        self.user=user
        self.title("El Rey de las Sábanas | Ventas e inventario")
        self.geometry("1024x640"); self.minsize(920,560)
        self.configure(bg="#07162d")
        self._style()
        self.module_windows={}
        self.module_frames={}
        self.module_builders={
            "Productos": self._build_products,
            "Clientes": self._build_customers,
            "Registrar venta": self._build_sales,
            "Historial": self._build_history,
            "Inventario": self._build_inventory,
            "Resumen del negocio": self._build_home,
            "Reportes": self._build_reports,
        }
        self._menu()
        home=tk.Frame(self,bg="#07162d")
        home.pack(fill="both",expand=True)
        logo_path=Path(__file__).resolve().parent.parent / "assets" / "logo_rey_sabanas.png"
        background_path=Path(__file__).resolve().parent.parent / "assets" / "welcome_background.png"
        try:
            logo_source=tk.PhotoImage(file=str(logo_path))
            self.icon_image=logo_source.subsample(48,48)
            self.iconphoto(True,self.icon_image)
            self.home_background=tk.PhotoImage(file=str(background_path))
            tk.Label(home,image=self.home_background,bg="#07162d",bd=0).place(relx=0.5,rely=0.5,anchor="center")
        except tk.TclError:
            tk.Label(home,text="El Rey de las Sábanas",bg="#07162d",fg="#e7bd61",
                     font=("Georgia",22,"bold")).place(relx=0.5,rely=0.5,anchor="center")
        self.status=tk.Label(self,text=f"👤  Operador conectado: {user['username']}     │     🛡  Rol: Administrador",
                             anchor="w",bg="#081b36",fg="#f4f4f4",font=("Segoe UI",9),padx=8,pady=5)
        self.status.pack(fill="x",side="bottom")

    def _style(self):
        s=ttk.Style(self)
        try:s.theme_use("clam")
        except tk.TclError:pass
        s.configure("TFrame",background="#1f1f1f")
        s.configure("TLabel",background="#1f1f1f",foreground="#f2f2f2",font=("Segoe UI",10))
        s.configure("Brand.TLabel",background="#1f1f1f",font=("Segoe UI",17,"bold"),foreground="#ffffff")
        s.configure("PageTitle.TLabel",background="#1f1f1f",font=("Segoe UI",12,"bold"),foreground="#ffffff")
        s.configure("Muted.TLabel",background="#1f1f1f",foreground="#c7c7c7")
        s.configure("TButton",font=("Segoe UI",9),padding=(10,7),background="#303030",
                    foreground="#f3f3f3",bordercolor="#444444",lightcolor="#444444",darkcolor="#252525")
        s.map("TButton",background=[("active","#a9564d"),("pressed","#8e463e")],
              foreground=[("disabled","#777777")])
        s.configure("TEntry",font=("Segoe UI",10),padding=(8,7),fieldbackground="#2b2b2b",
                    foreground="#f3f3f3",insertcolor="#ffffff",bordercolor="#555555",
                    lightcolor="#555555",darkcolor="#252525")
        s.configure("TCombobox",font=("Segoe UI",10),padding=(7,6),fieldbackground="#2b2b2b",
                    foreground="#f3f3f3",background="#353535",arrowcolor="#f3f3f3",
                    bordercolor="#555555",lightcolor="#555555",darkcolor="#252525")
        s.map("TCombobox",fieldbackground=[("readonly","#2b2b2b")],
              foreground=[("readonly","#f3f3f3")],selectbackground=[("readonly","#a9564d")],
              selectforeground=[("readonly","#ffffff")])
        s.configure("Treeview",font=("Segoe UI",9),rowheight=31,background="#303030",
                    fieldbackground="#303030",foreground="#f4f4f4",bordercolor="#4a4a4a",
                    lightcolor="#4a4a4a",darkcolor="#252525")
        s.map("Treeview",background=[("selected","#a9564d")],foreground=[("selected","#ffffff")])
        s.configure("Treeview.Heading",font=("Segoe UI",9,"bold"),background="#3b3b3b",
                    foreground="#ffffff",relief="flat",bordercolor="#555555",padding=(6,7))
        s.map("Treeview.Heading",background=[("active","#4a4a4a")])
        s.configure("TLabelframe",background="#1f1f1f",foreground="#eeeeee",bordercolor="#4a4a4a")
        s.configure("TLabelframe.Label",background="#1f1f1f",font=("Segoe UI",10,"bold"),foreground="#eeeeee")
        s.configure("TScrollbar",background="#444444",troughcolor="#242424",bordercolor="#242424",
                    arrowcolor="#eeeeee",lightcolor="#444444",darkcolor="#242424")

    def _menu(self):
        bar=tk.Frame(self,bg="#081b36",highlightbackground="#a9802e",highlightthickness=1)
        bar.pack(fill="x",side="top")
        maintenance=tk.Menu(bar,bg="#0b2142",fg="#f2f2f2",activebackground="#b8892e",
                            activeforeground="#ffffff",tearoff=False,bd=0)
        maintenance.add_command(label="Productos",command=lambda:self.open_module("Productos"))
        maintenance.add_command(label="Clientes",command=lambda:self.open_module("Clientes"))
        maintenance.add_separator()
        maintenance.add_command(label="Registrar venta",command=lambda:self.open_module("Registrar venta"))
        maintenance.add_command(label="Historial de ventas",command=lambda:self.open_module("Historial"))
        maintenance.add_command(label="Inventario",command=lambda:self.open_module("Inventario"))
        maintenance.add_separator()
        maintenance.add_command(label="Salir",command=self.destroy)
        reports=tk.Menu(bar,bg="#0b2142",fg="#f2f2f2",activebackground="#b8892e",
                        activeforeground="#ffffff",tearoff=False,bd=0)
        reports.add_command(label="Resumen del negocio",command=lambda:self.open_module("Resumen del negocio"))
        reports.add_command(label="Ventas y existencias",command=lambda:self.open_module("Reportes"))
        reports.add_separator()
        reports.add_command(label="Cambiar contraseña",command=self.change_password)
        style={"bg":"#081b36","fg":"#f2f2f2","activebackground":"#16345e",
               "activeforeground":"#ffffff","font":("Segoe UI",9),"relief":"flat",
               "bd":0,"padx":12,"pady":7,"anchor":"w","cursor":"hand2"}
        maintenance_button=tk.Button(bar,text="🛒  Mantenimiento",**style)
        maintenance_button.config(command=lambda:self._popup_menu(maintenance,maintenance_button))
        maintenance_button.pack(side="left")
        reports_button=tk.Button(bar,text="📊  Reportes",**style)
        reports_button.config(command=lambda:self._popup_menu(reports,reports_button))
        reports_button.pack(side="left")

    @staticmethod
    def _popup_menu(menu,button):
        try:
            menu.tk_popup(button.winfo_rootx(),button.winfo_rooty()+button.winfo_height())
        finally:
            menu.grab_release()

    def _tab(self,title,parent):
        frame=ttk.Frame(parent,padding=12)
        frame.pack(fill="both",expand=True)
        return frame

    def _build_home(self,parent):
        body=ttk.Frame(parent,padding=(22,18))
        body.pack(fill="both",expand=True)
        heading=ttk.Frame(body)
        heading.pack(fill="x",pady=(0,16))
        titlebox=ttk.Frame(heading)
        titlebox.pack(side="left",fill="y")
        ttk.Label(titlebox,text="Resumen del negocio",style="Brand.TLabel").pack(anchor="w")
        ttk.Label(titlebox,text=datetime.now().strftime("%d/%m/%Y"),style="Muted.TLabel").pack(anchor="w",pady=(3,0))
        actions=ttk.Frame(heading)
        actions.pack(side="right")
        ttk.Button(actions,text="Registrar venta",command=lambda:self.open_module("Registrar venta")).pack(side="left",padx=(0,8))
        ttk.Button(actions,text="Nuevo producto",command=lambda:self.open_module("Productos")).pack(side="left")

        cards=ttk.Frame(body)
        cards.pack(fill="x",pady=(0,16))
        for column in range(4):
            cards.columnconfigure(column,weight=1)
        self.home_stats={key:(tk.StringVar(),tk.StringVar()) for key in ("today","month","products","low")}
        metrics=(
            ("today","VENTAS DE HOY"),
            ("month","VENTAS DEL MES"),
            ("products","PRODUCTOS ACTIVOS"),
            ("low","STOCK BAJO (≤ 5)"),
        )
        for column,(key,label) in enumerate(metrics):
            card=tk.Frame(cards,bg="#2b2b2b",highlightbackground="#454545",highlightthickness=1,padx=15,pady=12)
            card.grid(row=0,column=column,sticky="nsew",padx=(0 if column==0 else 6,0 if column==3 else 6))
            tk.Label(card,text=label,bg="#2b2b2b",fg="#c8c8c8",font=("Segoe UI",8,"bold")).pack(anchor="w")
            tk.Label(card,textvariable=self.home_stats[key][0],bg="#2b2b2b",fg="#ffffff",font=("Segoe UI",19,"bold")).pack(anchor="w",pady=(5,1))
            tk.Label(card,textvariable=self.home_stats[key][1],bg="#2b2b2b",fg="#bcbcbc",font=("Segoe UI",9)).pack(anchor="w")

        panels=ttk.Frame(body)
        panels.pack(fill="both",expand=True)
        low_panel=ttk.LabelFrame(panels,text="Productos con stock bajo",padding=9)
        low_panel.pack(side="left",fill="both",expand=True,padx=(0,7))
        recent_panel=ttk.LabelFrame(panels,text="Últimas ventas",padding=9)
        recent_panel.pack(side="left",fill="both",expand=True,padx=(7,0))
        self.home_low_tree=self._tree(low_panel,("code","name","stock"),("Código","Producto","Stock"),(110,270,75))
        self.home_low_tree.column("stock",anchor="center")
        self.home_sales_tree=self._tree(recent_panel,("receipt","customer","total","date"),
                                        ("Boleta","Cliente","Total (S/)","Fecha"),(145,190,105,145))
        self.home_sales_tree.column("total",anchor="e")
        self.refresh_dashboard()

    def refresh_dashboard(self):
        if not hasattr(self,"home_stats"):return
        daily,monthly,_top,_stock=services.report_summary()
        products=services.list_products()
        low=[p for p in products if p["stock"]<=5]
        values={
            "today":(f"S/ {daily['total']:.2f}",f"{daily['n']} venta(s)"),
            "month":(f"S/ {monthly['total']:.2f}",f"{monthly['n']} venta(s)"),
            "products":(str(len(products)),"En el catálogo"),
            "low":(str(len(low)),"Revisar reposición"),
        }
        for key,(value,detail) in values.items():
            self.home_stats[key][0].set(value)
            self.home_stats[key][1].set(detail)
        if hasattr(self,"home_low_tree"):
            self.home_low_tree.delete(*self.home_low_tree.get_children())
            for p in low:
                self.home_low_tree.insert("","end",values=(p["code"],p["name"],p["stock"]))
        if hasattr(self,"home_sales_tree"):
            self.home_sales_tree.delete(*self.home_sales_tree.get_children())
            for sale in services.list_sales()[:8]:
                self.home_sales_tree.insert("","end",values=(sale["receipt_number"],sale["customer_name"],
                                                               f"{sale['total']:.2f}",sale["sold_at"][:16]))

    def open_module(self,title):
        window=self.module_windows.get(title)
        if window is None or not window.winfo_exists():
            window=tk.Toplevel(self)
            window.title(f"{title} | El Rey de las Sábanas")
            window.geometry("1024x640")
            window.minsize(850,500)
            window.configure(bg="#1f1f1f")
            self.module_windows[title]=window
            frame=ttk.Frame(window)
            frame.pack(fill="both",expand=True)
            self.module_frames[title]=frame
            window.protocol("WM_DELETE_WINDOW",window.withdraw)
            self.module_builders[title](frame)
        else:
            window.deiconify()
        window.lift()
        window.focus_force()
        self.set_status(f"Operador conectado: {self.user['username']}  |  Rol: Administrador  |  {title}")

    def _tree(self,parent,columns,headings,widths=None):
        wrap=ttk.Frame(parent); wrap.pack(fill="both",expand=True)
        tree=ttk.Treeview(wrap,columns=columns,show="headings",selectmode="browse")
        for i,(col,label) in enumerate(zip(columns,headings)):
            tree.heading(col,text=label); tree.column(col,width=(widths[i] if widths else 120),anchor="w")
        y=ttk.Scrollbar(wrap,orient="vertical",command=tree.yview); x=ttk.Scrollbar(wrap,orient="horizontal",command=tree.xview)
        tree.configure(yscrollcommand=y.set,xscrollcommand=x.set)
        tree.grid(row=0,column=0,sticky="nsew"); y.grid(row=0,column=1,sticky="ns"); x.grid(row=1,column=0,sticky="ew")
        wrap.rowconfigure(0,weight=1); wrap.columnconfigure(0,weight=1)
        return tree

    def _controls(self,parent,placeholder,search_command):
        bar=ttk.Frame(parent); bar.pack(fill="x",pady=(0,10))
        entry=ttk.Entry(bar,width=32); entry.pack(side="left"); entry.insert(0,placeholder)
        entry.bind("<FocusIn>",lambda _e:self._clear_search_hint(entry,placeholder))
        query=lambda:"" if entry.get()==placeholder else entry.get()
        entry.bind("<Return>",lambda _e:search_command(query()))
        ttk.Button(bar,text="Buscar",command=lambda:search_command(query())).pack(side="left",padx=6)
        def show_all():
            entry.delete(0,"end")
            search_command("")
        ttk.Button(bar,text="Mostrar todo",command=show_all).pack(side="left")
        return bar,entry

    def _build_products(self,parent):
        tab=self._tab("Productos",parent)
        ttk.Label(tab,text="Catálogo de productos",style="PageTitle.TLabel").pack(anchor="w",pady=(0,12))
        bar,_=self._controls(tab,"Buscar por código o nombre",self.refresh_products)
        ttk.Button(bar,text="Nuevo producto",command=self.new_product).pack(side="right")
        ttk.Button(bar,text="Editar",command=self.edit_product).pack(side="right",padx=6)
        ttk.Button(bar,text="Desactivar",command=self.deactivate_product).pack(side="right")
        self.products_count=ttk.Label(tab,text="0 producto(s) encontrado(s)",style="Muted.TLabel")
        self.products_count.pack(anchor="w",pady=(0,8))
        self.products_tree=self._tree(tab,("id","code","name","description","price","stock"),("ID","Código","Producto","Descripción","Precio (S/)","Stock"),(55,110,220,300,100,80))
        self.products_tree.column("id",width=50,anchor="center"); self.products_tree.column("price",anchor="e");self.products_tree.column("stock",anchor="center")
        self.refresh_products()

    def refresh_products(self,search=""):
        if not hasattr(self,"products_tree"):return
        self.products_tree.delete(*self.products_tree.get_children())
        products=services.list_products(search)
        for p in products:self.products_tree.insert("","end",values=(p["id"],p["code"],p["name"],p["description"],f"{p['price']:.2f}",p["stock"]))
        self.products_count.config(text=f"{len(products)} producto(s) encontrado(s)")
        self.refresh_sale_products()
        self.refresh_inventory()
        self.refresh_dashboard()

    def _selected(self,tree):
        sel=tree.selection()
        if not sel:
            messagebox.showinfo("Selecciona un registro","Primero selecciona una fila.",parent=tree.winfo_toplevel()); return None
        return tree.item(sel[0],"values")

    def _parent_for(self,title):
        parent=self.module_windows.get(title)
        return parent if parent is not None and parent.winfo_exists() else self

    def new_product(self):
        parent=self._parent_for("Productos")
        d=DataDialog(parent,"Nuevo producto",[("code","Código",""),("name","Nombre",""),("description","Descripción",""),("price","Precio (S/)","0.00"),("stock","Stock inicial","0")])
        self.wait_window(d)
        if d.result:
            try:services.save_product(d.result["code"],d.result["name"],d.result["description"],float(d.result["price"]),int(d.result["stock"]));self.refresh_products();self.set_status("Producto guardado")
            except (ValueError,services.AppError) as e:messagebox.showerror("No se pudo guardar",str(e),parent=parent)

    def edit_product(self):
        row=self._selected(self.products_tree)
        if not row:return
        pid=int(row[0]); item=next(p for p in services.list_products(include_inactive=True) if p["id"]==pid)
        vals={"code":item["code"],"name":item["name"],"description":item["description"],"price":str(item["price"]),"stock":str(item["stock"])}
        parent=self._parent_for("Productos")
        d=DataDialog(parent,"Editar producto",[("code","Código",""),("name","Nombre",""),("description","Descripción",""),("price","Precio (S/)",""),("stock","Stock","0")],vals)
        self.wait_window(d)
        if d.result:
            try:services.save_product(d.result["code"],d.result["name"],d.result["description"],float(d.result["price"]),int(d.result["stock"]),pid);self.refresh_products();self.set_status("Producto actualizado")
            except (ValueError,services.AppError) as e:messagebox.showerror("No se pudo actualizar",str(e),parent=parent)

    def deactivate_product(self):
        row=self._selected(self.products_tree)
        if row and messagebox.askyesno("Desactivar producto",f"¿Desactivar {row[2]}?",parent=self):
            services.deactivate_product(int(row[0]));self.refresh_products();self.set_status("Producto desactivado")

    def _build_customers(self,parent):
        tab=self._tab("Clientes",parent)
        ttk.Label(tab,text="Catálogo de clientes",style="PageTitle.TLabel").pack(anchor="w",pady=(0,12))
        search=ttk.Frame(tab);search.pack(fill="x",pady=(0,12))
        self.customer_search=ttk.Entry(search)
        self.customer_search.insert(0,"Buscar por documento o nombre")
        self.customer_search.pack(side="left",fill="x",expand=True,padx=(0,10))
        self.customer_search.bind("<FocusIn>",lambda _e:self._clear_search_hint(self.customer_search,"Buscar por documento o nombre"))
        self.customer_search.bind("<Return>",lambda _e:self.refresh_customers(self.customer_search.get()))
        ttk.Button(search,text="Buscar",command=lambda:self.refresh_customers(self.customer_search.get())).pack(side="right")
        ttk.Label(tab,text="Clientes encontrados:",style="Muted.TLabel").pack(anchor="w")
        self.customer_count_value=ttk.Label(tab,text="0",style="Muted.TLabel")
        self.customer_count_value.pack(anchor="w",pady=(6,10))
        self.customers_tree=self._tree(tab,("id","document","name","address","phone"),
                                       ("","RUC / DNI","Nombre / razón social","Dirección","Teléfono"),(1,150,290,380,180))
        self.customers_tree.column("id",width=0,minwidth=0,stretch=False)
        self.customers_tree.column("document",width=150)
        self.customers_tree.column("name",width=290)
        self.customers_tree.column("address",width=380)
        self.customers_tree.column("phone",width=180)
        footer=ttk.Frame(tab);footer.pack(fill="x",pady=(10,0))
        self.customer_footer=ttk.Label(footer,text="0 cliente(s) encontrado(s)",style="Muted.TLabel")
        self.customer_footer.pack(side="left")
        ttk.Button(footer,text="Editar",command=self.edit_customer).pack(side="right",padx=(8,0))
        ttk.Button(footer,text="Nuevo cliente",command=self.new_customer).pack(side="right")
        self.refresh_customers()

    def refresh_customers(self,search=""):
        if not hasattr(self,"customers_tree"):return
        search=search.strip()
        if search=="Buscar por documento o nombre":search=""
        self.customers_tree.delete(*self.customers_tree.get_children())
        customers=services.list_customers(search)
        for c in customers:self.customers_tree.insert("","end",values=(c["id"],c["document"],c["name"],c["address"],c["phone"]))
        if hasattr(self,"customer_count_value"):
            self.customer_count_value.config(text=str(len(customers)))
            self.customer_footer.config(text=f"{len(customers)} cliente(s) encontrado(s)")
        self.refresh_sale_customers()

    @staticmethod
    def _clear_search_hint(entry,hint):
        if entry.get()==hint:entry.delete(0,"end")

    def new_customer(self):
        parent=self._parent_for("Clientes")
        d=DataDialog(parent,"Nuevo cliente",[("document","DNI o RUC",""),("name","Nombre / razón social",""),("address","Dirección",""),("phone","Teléfono","")]);self.wait_window(d)
        if d.result:
            try:services.save_customer(**d.result);self.refresh_customers();self.set_status("Cliente guardado")
            except services.AppError as e:messagebox.showerror("No se pudo guardar",str(e),parent=parent)

    def edit_customer(self):
        row=self._selected(self.customers_tree)
        if not row:return
        cid=int(row[0]); values={"document":row[1],"name":row[2],"address":row[3],"phone":row[4]}
        parent=self._parent_for("Clientes")
        d=DataDialog(parent,"Editar cliente",[("document","DNI o RUC",""),("name","Nombre / razón social",""),("address","Dirección",""),("phone","Teléfono","")],values);self.wait_window(d)
        if d.result:
            try:services.save_customer(**d.result,customer_id=cid);self.refresh_customers();self.set_status("Cliente actualizado")
            except services.AppError as e:messagebox.showerror("No se pudo actualizar",str(e),parent=parent)

    def _build_sales(self,parent):
        tab=self._tab("Registrar venta",parent)
        ttk.Label(tab,text="Registro de venta",style="PageTitle.TLabel").pack(anchor="w",pady=(0,12))
        top=ttk.Frame(tab);top.pack(fill="x",pady=(0,10))
        ttk.Label(top,text="Cliente:").pack(side="left")
        self.customer_combo=ttk.Combobox(top,state="readonly",width=48);self.customer_combo.pack(side="left",padx=8)
        ttk.Label(top,text="(opcional)",style="Muted.TLabel").pack(side="left")
        self.customer_map={};self.refresh_sale_customers()
        columns=ttk.Frame(tab);columns.pack(fill="both",expand=True)
        left=ttk.LabelFrame(columns,text="Productos disponibles",padding=8);left.pack(side="left",fill="both",expand=True,padx=(0,6))
        right=ttk.LabelFrame(columns,text="Detalle de la venta",padding=8);right.pack(side="left",fill="both",expand=True,padx=(6,0))
        self.sale_product_tree=self._tree(left,("id","code","name","price","stock"),("ID","Código","Producto","Precio","Stock"),(45,90,190,80,60))
        self.sale_product_tree.column("id",width=40,anchor="center")
        qtyrow=ttk.Frame(left);qtyrow.pack(fill="x",pady=8)
        ttk.Label(qtyrow,text="Cantidad").pack(side="left");self.qty_entry=ttk.Entry(qtyrow,width=8);self.qty_entry.insert(0,"1");self.qty_entry.pack(side="left",padx=6)
        ttk.Button(qtyrow,text="Agregar →",command=self.add_to_cart).pack(side="right")
        self.cart_tree=self._tree(right,("id","name","quantity","unit","total"),("ID","Producto","Cant.","Precio","Importe"),(40,190,55,80,90))
        self.cart_tree.column("id",width=35,anchor="center")
        actions=ttk.Frame(right);actions.pack(fill="x",pady=8)
        ttk.Button(actions,text="Quitar seleccionado",command=self.remove_cart_item).pack(side="left")
        self.total_label=ttk.Label(actions,text="Total: S/ 0.00",font=("Segoe UI",12,"bold"));self.total_label.pack(side="right")
        ttk.Button(tab,text="Confirmar venta y emitir boleta",command=self.confirm_sale).pack(anchor="e",pady=(10,0))
        self.cart={};self.sale_products={};self.refresh_sale_products()

    def refresh_sale_customers(self):
        if not hasattr(self,"customer_combo"):return
        rows=services.list_customers(); self.customer_map={"Cliente ocasional":None}
        for c in rows:self.customer_map[f"{c['document']} — {c['name']}"]=c["id"]
        self.customer_combo["values"]=list(self.customer_map)
        if not self.customer_combo.get():self.customer_combo.set("Cliente ocasional")

    def refresh_sale_products(self):
        if not hasattr(self,"sale_product_tree"):return
        self.sale_product_tree.delete(*self.sale_product_tree.get_children());self.sale_products={}
        for p in services.list_products():
            if p["stock"]>0:
                self.sale_product_tree.insert("","end",values=(p["id"],p["code"],p["name"],f"{p['price']:.2f}",p["stock"]))
                self.sale_products[p["id"]]=p

    def add_to_cart(self):
        row=self._selected(self.sale_product_tree)
        if not row:return
        try:qty=int(self.qty_entry.get())
        except ValueError:messagebox.showerror("Cantidad inválida","Escribe una cantidad entera.",parent=self);return
        pid=int(row[0]);p=self.sale_products[pid];newqty=self.cart.get(pid,0)+qty
        if qty<=0 or newqty>p["stock"]:messagebox.showerror("Cantidad inválida",f"Hay {p['stock']} unidades disponibles.",parent=self);return
        self.cart[pid]=newqty;self.draw_cart()

    def draw_cart(self):
        self.cart_tree.delete(*self.cart_tree.get_children());total=0
        for pid,qty in self.cart.items():
            p=self.sale_products[pid];line=round(p["price"]*qty,2);total+=line
            self.cart_tree.insert("","end",iid=str(pid),values=(pid,p["name"],qty,f"{p['price']:.2f}",f"{line:.2f}"))
        self.total_label.config(text=f"Total: S/ {total:.2f}")

    def remove_cart_item(self):
        row=self._selected(self.cart_tree)
        if row:self.cart.pop(int(row[0]),None);self.draw_cart()

    def confirm_sale(self):
        parent=self._parent_for("Registrar venta")
        if not self.cart:messagebox.showinfo("Venta vacía","Agrega productos antes de confirmar.",parent=parent);return
        if not messagebox.askyesno("Confirmar venta","¿Registrar la venta y descontar el stock?",parent=parent):return
        try:
            customer_id=self.customer_map.get(self.customer_combo.get())
            receipt=services.register_sale(customer_id,list(self.cart.items()),self.user["id"])
            self.cart.clear();self.draw_cart();self.refresh_products();self.refresh_history();self.refresh_inventory();self.refresh_reports()
            sale=next(s for s in services.list_sales(receipt) if s["receipt_number"]==receipt)
            self.show_receipt(sale["id"]);self.set_status(f"Venta registrada: {receipt}")
        except services.AppError as e:messagebox.showerror("No se pudo registrar la venta",str(e),parent=parent)

    def show_receipt(self,sale_id):
        sale,items=services.sale_details(sale_id)
        w=tk.Toplevel(self._parent_for("Historial"));w.title(f"Boleta interna {sale['receipt_number']}");w.geometry("480x520")
        w.configure(bg="#1f1f1f")
        text=tk.Text(w,wrap="none",font=("Consolas",10),padx=18,pady=14,bg="#2d2d2d",fg="#f3f3f3",insertbackground="#ffffff")
        text.pack(fill="both",expand=True,padx=12,pady=12)
        text.insert("end","EL REY DE LAS SÁBANAS\nCOMPROBANTE INTERNO DE VENTA\n")
        text.insert("end","="*42+f"\nBoleta: {sale['receipt_number']}\nFecha: {sale['sold_at']}\nCliente: {sale['customer_name']}\n"+"-"*42+"\n")
        for it in items:text.insert("end",f"{it['quantity']:>3} x {it['product_name'][:20]:20} S/ {it['line_total']:>8.2f}\n")
        text.insert("end","-"*42+f"\nTOTAL: S/ {sale['total']:.2f}\n\nEste comprobante es de uso interno.\nNo es una boleta electrónica SUNAT.\n")
        text.config(state="disabled")
        ttk.Button(w,text="Cerrar",command=w.destroy).pack(pady=8)

    def _build_history(self,parent):
        tab=self._tab("Historial",parent)
        ttk.Label(tab,text="Historial de ventas",style="PageTitle.TLabel").pack(anchor="w",pady=(0,12))
        bar,_=self._controls(tab,"Buscar por boleta o cliente",self.refresh_history)
        ttk.Button(bar,text="Ver boleta",command=self.view_selected_receipt).pack(side="right")
        self.history_tree=self._tree(tab,("id","receipt","customer","total","date"),("ID","N.º de boleta","Cliente","Total (S/)","Fecha"),(55,170,350,120,210))
        self.history_tree.column("id",width=50,anchor="center");self.history_tree.column("total",anchor="e")
        self.history_tree.bind("<Double-1>",lambda _e:self.view_selected_receipt())
        self.refresh_history()

    def refresh_history(self,search=""):
        if not hasattr(self,"history_tree"):return
        self.history_tree.delete(*self.history_tree.get_children())
        for s in services.list_sales(search):self.history_tree.insert("","end",values=(s["id"],s["receipt_number"],s["customer_name"],f"{s['total']:.2f}",s["sold_at"]))

    def view_selected_receipt(self):
        row=self._selected(self.history_tree)
        if row:self.show_receipt(int(row[0]))

    def _build_inventory(self,parent):
        tab=self._tab("Inventario",parent)
        ttk.Label(tab,text="Movimientos de inventario",style="PageTitle.TLabel").pack(anchor="w",pady=(0,12))
        bar=ttk.Frame(tab);bar.pack(fill="x",pady=(0,10))
        ttk.Button(bar,text="Registrar entrada de stock",command=self.stock_entry).pack(side="right")
        self.inventory_tree=self._tree(tab,("id","code","name","stock","type","quantity","note","date"),("ID","Código","Producto","Stock actual","Movimiento","Cantidad","Detalle","Fecha"),(45,100,190,100,110,80,200,190))
        self.inventory_tree.column("id",width=45,anchor="center");self.refresh_inventory()

    def refresh_inventory(self):
        if not hasattr(self,"inventory_tree"):return
        self.inventory_tree.delete(*self.inventory_tree.get_children())
        products={p["id"]:p for p in services.list_products(include_inactive=True)}
        for m in services.list_movements():
            p=products.get(m["product_id"]);stock=p["stock"] if p else "—"
            self.inventory_tree.insert("","end",values=(m["id"],m["product_code"],m["product_name"],stock,m["movement_type"],m["quantity"],m["note"],m["moved_at"]))

    def stock_entry(self):
        products=services.list_products()
        parent=self._parent_for("Inventario")
        if not products:messagebox.showinfo("Sin productos","Registra un producto primero.",parent=parent);return
        win=tk.Toplevel(parent);win.title("Entrada de inventario");win.resizable(False,False);win.transient(parent);win.grab_set()
        win.configure(bg="#1f1f1f")
        box=ttk.Frame(win,padding=18);box.pack()
        ttk.Label(box,text="Producto").grid(row=0,column=0,sticky="w",pady=5)
        mapping={f"{p['code']} — {p['name']} (stock {p['stock']})":p for p in products};combo=ttk.Combobox(box,values=list(mapping),state="readonly",width=42);combo.grid(row=0,column=1,pady=5);combo.current(0)
        ttk.Label(box,text="Cantidad recibida").grid(row=1,column=0,sticky="w",pady=5);qty=ttk.Entry(box,width=18);qty.grid(row=1,column=1,sticky="w",pady=5)
        ttk.Label(box,text="Nota").grid(row=2,column=0,sticky="w",pady=5);note=ttk.Entry(box,width=44);note.grid(row=2,column=1,pady=5)
        def save():
            try:services.add_stock(mapping[combo.get()]["id"],int(qty.get()),note.get());self.refresh_products();self.refresh_inventory();win.destroy();self.set_status("Entrada de inventario registrada")
            except (ValueError,services.AppError) as e:messagebox.showerror("No se pudo registrar",str(e),parent=win)
        ttk.Button(box,text="Guardar entrada",command=save).grid(row=3,column=1,sticky="e",pady=(10,0))

    def _build_reports(self,parent):
        tab=self._tab("Reportes",parent)
        top=ttk.Frame(tab);top.pack(fill="x",pady=(2,12))
        ttk.Label(top,text="Resumen de ventas, productos y existencias",style="PageTitle.TLabel").pack(side="left")
        ttk.Button(top,text="Actualizar",command=self.refresh_reports).pack(side="right")
        self.report_vars={key:tk.StringVar(value="—") for key in ("daily","monthly")}
        cards=ttk.Frame(tab);cards.pack(fill="x",pady=(0,12))
        for i,(key,title) in enumerate((("daily","Ventas de hoy"),("monthly","Ventas del mes"))):
            card=ttk.LabelFrame(cards,text=title,padding=15);card.grid(row=0,column=i,sticky="ew",padx=5);cards.columnconfigure(i,weight=1)
            ttk.Label(card,textvariable=self.report_vars[key],font=("Segoe UI",15,"bold"),foreground="#173b63").pack()
        self.report_top=self._tree(tab,("name","quantity","total"),("Producto más vendido del mes","Unidades","Ventas (S/)"),(420,120,150))
        self.report_top.column("quantity",anchor="center");self.report_top.column("total",anchor="e")
        ttk.Label(tab,text="Stock disponible (ordenado desde el menor)",font=("Segoe UI",10,"bold")).pack(anchor="w",pady=(12,5))
        self.report_stock=self._tree(tab,("code","name","stock"),("Código","Producto","Stock"),(140,470,110))
        self.report_stock.column("stock",anchor="center")
        self.refresh_reports()

    def refresh_reports(self):
        if not hasattr(self,"report_top"):return
        daily,monthly,top,stock=services.report_summary()
        self.report_vars["daily"].set(f"{daily['n']} ventas  |  S/ {daily['total']:.2f}")
        self.report_vars["monthly"].set(f"{monthly['n']} ventas  |  S/ {monthly['total']:.2f}")
        self.report_top.delete(*self.report_top.get_children())
        for p in top:self.report_top.insert("","end",values=(p["product_name"],p["quantity"],f"{p['total']:.2f}"))
        self.report_stock.delete(*self.report_stock.get_children())
        for p in stock:self.report_stock.insert("","end",values=(p["code"],p["name"],p["stock"]))

    def change_password(self):
        current=simpledialog.askstring("Cambiar contraseña","Contraseña actual:",show="•",parent=self)
        if current is None:return
        new=simpledialog.askstring("Cambiar contraseña","Nueva contraseña (mínimo 8 caracteres):",show="•",parent=self)
        if new is None:return
        confirm=simpledialog.askstring("Cambiar contraseña","Repite la nueva contraseña:",show="•",parent=self)
        if confirm is None:return
        if new!=confirm:messagebox.showerror("No coincide","Las contraseñas nuevas no coinciden.",parent=self);return
        try:services.change_password(self.user["id"],current,new);messagebox.showinfo("Seguridad","Contraseña actualizada.",parent=self)
        except services.AppError as e:messagebox.showerror("No se pudo cambiar",str(e),parent=self)

    def set_status(self,text):self.status.config(text=text)


def main():
    initialize()
    root=tk.Tk();root.withdraw()
    # El diálogo independiente evita que Windows oculte el acceso junto con
    # la ventana raíz retirada de pantalla.
    login=LoginDialog(None)
    login.lift()
    login.focus_force()
    root.wait_window(login)
    if login.result:
        root.destroy();app=App(login.result);app.mainloop()
    else:root.destroy()
