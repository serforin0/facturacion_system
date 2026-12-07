#!/usr/bin/env python3
"""Seguimiento de envíos de CV. El progreso se guarda en seguimiento.db (SQLite), junto a este archivo."""

import json
import sqlite3
import webbrowser
from datetime import datetime
from pathlib import Path

import tkinter as tk
from tkinter import ttk

CARPETA = Path(__file__).resolve().parent
EMPRESAS = CARPETA / "empresas.json"
DB = CARPETA / "seguimiento.db"
PROGRESO_JSON = CARPETA / "progreso.json"

ESTADOS = (
    ("sin_enviar", "Sin enviar CV"),
    ("enviado", "CV enviado"),
    ("entrevista", "Entrevista"),
    ("aprobado", "Aprobado"),
    ("rechazado", "Rechazado"),
)
ETIQUETA = dict(ESTADOS)
FONDO = {
    "sin_enviar": "#ffffff",
    "enviado": "#dbeafe",
    "entrevista": "#fef3c7",
    "aprobado": "#d1fae5",
    "rechazado": "#fee2e2",
}


def clave(empresa):
    return empresa["nombre"] + "\n" + empresa["sitio"]


def cargar_empresas():
    return json.loads(EMPRESAS.read_text(encoding="utf-8"))


def conectar():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS progreso (
            clave TEXT PRIMARY KEY,
            estado TEXT NOT NULL,
            nota TEXT NOT NULL DEFAULT '',
            actualizado TEXT NOT NULL
        )
        """
    )
    conn.commit()
    _importar_json_viejo(conn)
    return conn


def _importar_json_viejo(conn):
    """Si todavía existe progreso.json de la versión anterior, lo pasa a la base una sola vez."""
    if not PROGRESO_JSON.exists():
        return
    ya_hay = conn.execute("SELECT COUNT(*) FROM progreso").fetchone()[0]
    if ya_hay:
        return
    datos = json.loads(PROGRESO_JSON.read_text(encoding="utf-8"))
    for llave, dato in datos.items():
        conn.execute(
            """
            INSERT INTO progreso (clave, estado, nota, actualizado)
            VALUES (?, ?, ?, ?)
            """,
            (
                llave,
                dato.get("estado", "sin_enviar"),
                dato.get("nota", ""),
                dato.get("actualizado", ""),
            ),
        )
    conn.commit()
    PROGRESO_JSON.rename(PROGRESO_JSON.with_name("progreso.json.importado"))


def cargar_progreso(conn):
    filas = conn.execute("SELECT clave, estado, nota, actualizado FROM progreso").fetchall()
    return {
        fila["clave"]: {
            "estado": fila["estado"],
            "nota": fila["nota"],
            "actualizado": fila["actualizado"],
        }
        for fila in filas
    }


def guardar_empresa(conn, llave, estado, nota, actualizado):
    conn.execute(
        """
        INSERT INTO progreso (clave, estado, nota, actualizado)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(clave) DO UPDATE SET
            estado = excluded.estado,
            nota = excluded.nota,
            actualizado = excluded.actualizado
        """,
        (llave, estado, nota, actualizado),
    )
    conn.commit()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Seguimiento de empresas")
        self.geometry("1100x700")
        self.minsize(860, 520)
        self.configure(bg="#f8fafc")

        self.db = conectar()
        self.empresas = cargar_empresas()
        self.progreso = cargar_progreso(self.db)
        self.filtro = tk.StringVar(value="todos")
        self.busqueda = tk.StringVar()
        self.nota = tk.StringVar()
        self.aviso = tk.StringVar(
            value=f"{len(self.empresas)} empresas. Los cambios se guardan en seguimiento.db."
        )
        self.protocol("WM_DELETE_WINDOW", self._cerrar)
        self._fila_actual = None

        self._armar()
        self.busqueda.trace_add("write", lambda *_: self.refrescar())
        self.filtro.trace_add("write", lambda *_: self.refrescar())
        self.refrescar()

    def _armar(self):
        marco = ttk.Frame(self, padding=12)
        marco.pack(fill="both", expand=True)
        marco.columnconfigure(0, weight=1)
        marco.rowconfigure(2, weight=1)

        titulo = ttk.Label(marco, text="Seguimiento de CV", font=("Segoe UI", 16, "bold"))
        titulo.grid(row=0, column=0, sticky="w")
        self.contadores = ttk.Label(marco, text="")
        self.contadores.grid(row=0, column=1, sticky="e")

        barra = ttk.Frame(marco)
        barra.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 8))
        ttk.Label(barra, text="Buscar").pack(side="left")
        entrada = ttk.Entry(barra, textvariable=self.busqueda, width=36)
        entrada.pack(side="left", padx=(6, 16))
        ttk.Label(barra, text="Ver").pack(side="left")
        opciones = [("todos", "Todas")] + list(ESTADOS)
        self._nombres_filtro = {item[0]: item[1] for item in opciones}
        self.filtro_visible = tk.StringVar(value="Todas")
        self.combo_filtro = ttk.Combobox(
            barra,
            textvariable=self.filtro_visible,
            state="readonly",
            width=18,
            values=[item[1] for item in opciones],
        )
        self.combo_filtro.pack(side="left", padx=6)
        self.combo_filtro.bind("<<ComboboxSelected>>", self._al_filtrar)

        columnas = ("nombre", "region", "estado", "nota")
        self.tabla = ttk.Treeview(marco, columns=columnas, show="headings", selectmode="browse")
        self.tabla.heading("nombre", text="Empresa")
        self.tabla.heading("region", text="Región")
        self.tabla.heading("estado", text="Estado")
        self.tabla.heading("nota", text="Nota")
        self.tabla.column("nombre", width=240, anchor="w")
        self.tabla.column("region", width=280, anchor="w")
        self.tabla.column("estado", width=140, anchor="w")
        self.tabla.column("nota", width=280, anchor="w")
        for estado, color in FONDO.items():
            self.tabla.tag_configure(estado, background=color)
        self.tabla.grid(row=2, column=0, columnspan=2, sticky="nsew")
        scroll = ttk.Scrollbar(marco, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)
        scroll.grid(row=2, column=2, sticky="ns")
        self.tabla.bind("<<TreeviewSelect>>", self._al_elegir)
        self.tabla.bind("<Double-1>", lambda _e: self.abrir_sitio())

        pie = ttk.Frame(marco)
        pie.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self.seleccion = ttk.Label(pie, text="Elige una empresa", font=("Segoe UI", 11, "bold"))
        self.seleccion.pack(anchor="w")
        self.sitio = ttk.Label(pie, text="")
        self.sitio.pack(anchor="w", pady=(0, 6))

        botones = ttk.Frame(pie)
        botones.pack(anchor="w", fill="x")
        for estado, texto in ESTADOS:
            ttk.Button(
                botones,
                text=texto,
                command=lambda estado=estado: self.marcar(estado),
            ).pack(side="left", padx=(0, 6))
        ttk.Button(botones, text="Abrir sitio", command=self.abrir_sitio).pack(side="left", padx=(12, 0))

        notas = ttk.Frame(pie)
        notas.pack(anchor="w", fill="x", pady=(8, 0))
        ttk.Label(notas, text="Nota").pack(side="left")
        ttk.Entry(notas, textvariable=self.nota, width=70).pack(side="left", padx=6)
        ttk.Button(notas, text="Guardar nota", command=self.guardar_nota).pack(side="left")

        ttk.Label(marco, textvariable=self.aviso).grid(row=4, column=0, columnspan=2, sticky="w", pady=(8, 0))

    def _al_filtrar(self, _event=None):
        visible = self.filtro_visible.get()
        for clave_estado, nombre in self._nombres_filtro.items():
            if nombre == visible:
                self.filtro.set(clave_estado)
                return

    def estado_de(self, empresa):
        dato = self.progreso.get(clave(empresa), {})
        return dato.get("estado", "sin_enviar")

    def nota_de(self, empresa):
        return self.progreso.get(clave(empresa), {}).get("nota", "")

    def empresas_visibles(self):
        texto = self.busqueda.get().strip().casefold()
        filtro = self.filtro.get()
        visibles = []
        for empresa in self.empresas:
            if filtro != "todos" and self.estado_de(empresa) != filtro:
                continue
            if texto:
                blob = " ".join(
                    (empresa["nombre"], empresa["sitio"], empresa["region"], self.nota_de(empresa))
                ).casefold()
                if texto not in blob:
                    continue
            visibles.append(empresa)
        return visibles

    def refrescar(self):
        elegida = self._fila_actual
        self.tabla.delete(*self.tabla.get_children())
        cuenta = {estado: 0 for estado, _ in ESTADOS}
        for empresa in self.empresas:
            cuenta[self.estado_de(empresa)] += 1
        self.contadores.configure(
            text=(
                f"Sin enviar {cuenta['sin_enviar']}   "
                f"Enviados {cuenta['enviado']}   "
                f"Entrevista {cuenta['entrevista']}   "
                f"Aprobados {cuenta['aprobado']}   "
                f"Rechazados {cuenta['rechazado']}"
            )
        )
        self._visibles = self.empresas_visibles()
        for indice, empresa in enumerate(self._visibles):
            estado = self.estado_de(empresa)
            self.tabla.insert(
                "",
                "end",
                iid=str(indice),
                values=(empresa["nombre"], empresa["region"], ETIQUETA[estado], self.nota_de(empresa)),
                tags=(estado,),
            )
        if elegida is not None:
            for indice, empresa in enumerate(self._visibles):
                if clave(empresa) == clave(elegida):
                    self.tabla.selection_set(str(indice))
                    self.tabla.see(str(indice))
                    return
        self._fila_actual = None

    def empresa_elegida(self):
        sel = self.tabla.selection()
        if not sel:
            return None
        return self._visibles[int(sel[0])]

    def _al_elegir(self, _event=None):
        empresa = self.empresa_elegida()
        self._fila_actual = empresa
        if empresa is None:
            return
        self.seleccion.configure(text=empresa["nombre"])
        self.sitio.configure(text=f"{empresa['sitio']}  ·  {empresa['region']}")
        self.nota.set(self.nota_de(empresa))

    def _guardar_empresa(self, empresa, estado=None, nota=None):
        actual = self.progreso.get(clave(empresa), {})
        if estado is None:
            estado = actual.get("estado", "sin_enviar")
        if nota is None:
            nota = actual.get("nota", "")
        actualizado = datetime.now().strftime("%Y-%m-%d %H:%M")
        self.progreso[clave(empresa)] = {
            "estado": estado,
            "nota": nota,
            "actualizado": actualizado,
        }
        guardar_empresa(self.db, clave(empresa), estado, nota, actualizado)

    def marcar(self, estado):
        empresa = self.empresa_elegida()
        if empresa is None:
            self.aviso.set("Primero elige una empresa de la lista.")
            return
        self._guardar_empresa(empresa, estado=estado, nota=self.nota.get())
        self.aviso.set(f"{empresa['nombre']}: {ETIQUETA[estado]}. Guardado en seguimiento.db.")
        self.refrescar()

    def guardar_nota(self):
        empresa = self.empresa_elegida()
        if empresa is None:
            self.aviso.set("Primero elige una empresa de la lista.")
            return
        self._guardar_empresa(empresa, nota=self.nota.get())
        self.aviso.set(f"Nota de {empresa['nombre']} guardada.")
        self.refrescar()

    def abrir_sitio(self):
        empresa = self.empresa_elegida()
        if empresa is None:
            self.aviso.set("Primero elige una empresa de la lista.")
            return
        webbrowser.open(empresa["sitio"])

    def _cerrar(self):
        self.db.close()
        self.destroy()


def main():
    if not EMPRESAS.exists():
        raise SystemExit(f"No encuentro la lista: {EMPRESAS}")
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
