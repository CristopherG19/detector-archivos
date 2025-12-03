import os
import re
import datetime
import tkinter as tk
from tkinter import filedialog, scrolledtext, messagebox, font

# --- Configuración de Estilos ---
COLOR_FONDO = "#f0f0f0"       
COLOR_BTN_PRIMARIO = "#0056b3" 
COLOR_BTN_SECUNDARIO = "#5a6268" 
COLOR_TEXTO_BG = "#ffffff"    
FUENTE_MONOSPACE = ("Consolas", 10) 

# Variable global
ruta_actual_global = None

def ejecutar_analisis(ruta_carpeta):
    # 1. Obtener lista
    lista_referencia_str = text_area.get("1.0", tk.END).strip()
    if not lista_referencia_str:
        messagebox.showwarning("Advertencia", "El campo de lista de referencia está vacío.")
        return

    # --- Procesamiento de Lista ---
    lineas_ref = lista_referencia_str.split('\n')
    numeros_suministro_ref = set()
    datos_completos_ref = {} 
    
    posibles_encabezados = ["OC", "ORDEN", "N° DE SUMINISTRO", "SUMINISTRO"]
    datos_a_procesar = lineas_ref
    
    if lineas_ref:
        primera_linea = lineas_ref[0].upper().split()
        if any(enc in primera_linea for enc in posibles_encabezados):
             datos_a_procesar = lineas_ref[1:]

    for linea in datos_a_procesar:
        if not linea.strip():
            continue
        
        campos = re.split(r'\t|\s{2,}', linea.strip())
        
        if len(campos) >= 2:
            oc_raw = campos[0].strip()
            suministro_raw = campos[1].strip()
            resto_datos = " ".join(campos[2:]) if len(campos) > 2 else ""
            
            suministro = re.sub(r'\D', '', suministro_raw) 
            
            if suministro:
                numeros_suministro_ref.add(suministro)
                datos_completos_ref[suministro] = {
                    "OC": oc_raw,
                    "SUM": suministro_raw,
                    "RESTO": resto_datos
                }

    if not numeros_suministro_ref:
        messagebox.showerror("Error", "No se encontraron datos válidos (Col 1: OC, Col 2: Suministro).")
        return

    # --- Análisis de Carpeta ---
    archivos_encontrados_set = set()
    mapa_archivos_extra = {} 
    
    try:
        for ruta_actual, _, nombres_archivos in os.walk(ruta_carpeta):
            for nombre_archivo in nombres_archivos:
                if nombre_archivo.lower().endswith('.pdf'):
                    match = re.search(r'(\d+)', nombre_archivo) 
                    if match:
                        suministro_archivo = re.sub(r'\D', '', match.group(1))
                        archivos_encontrados_set.add(suministro_archivo)
                        
                        if suministro_archivo not in numeros_suministro_ref:
                             mapa_archivos_extra[suministro_archivo] = nombre_archivo
    except Exception as e:
        messagebox.showerror("Error", f"Error al leer carpeta: {e}")
        return

    # --- Comparación ---
    faltantes = numeros_suministro_ref.difference(archivos_encontrados_set)
    sobrantes = archivos_encontrados_set.difference(numeros_suministro_ref)

    # --- Generación del Reporte ---
    resultado_area.config(state="normal")
    resultado_area.delete("1.0", tk.END)
    
    # Encabezado
    resultado_area.insert(tk.END, "REPORTE DE VERIFICACIÓN\n", "header_principal")
    resultado_area.insert(tk.END, f"Ruta: {ruta_carpeta}\n", "normal")
    resultado_area.insert(tk.END, f"Fecha: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n", "normal")
    resultado_area.insert(tk.END, "-"*100 + "\n\n", "normal")
    
    # Sección Faltantes
    if faltantes:
        cant = len(faltantes)
        resultado_area.insert(tk.END, f"SECCION 1: ARCHIVOS NO ENCONTRADOS ({cant})\n", "titulo_rojo")
        resultado_area.insert(tk.END, "Acción requerida: Buscar estos archivos y agregarlos a la carpeta.\n", "normal_italic")
        
        header_tabla = f"{'ORDEN (OC)':<20} | {'SUMINISTRO':<15} | {'OBSERVACION / DETALLE'}\n"
        resultado_area.insert(tk.END, header_tabla, "tabla_header")
        resultado_area.insert(tk.END, "-"*100 + "\n", "normal")
        
        for sum_falta in sorted(list(faltantes)):
            datos = datos_completos_ref.get(sum_falta)
            linea = f"{datos['OC']:<20} | {datos['SUM']:<15} | {datos['RESTO']}\n"
            resultado_area.insert(tk.END, linea, "texto_falta")
        resultado_area.insert(tk.END, "\n")
    else:
        resultado_area.insert(tk.END, "[OK] LISTA COMPLETA: Todos los archivos de la lista están presentes.\n\n", "titulo_verde")

    # Sección Sobrantes
    if sobrantes:
        cant = len(sobrantes)
        resultado_area.insert(tk.END, f"SECCION 2: NO LISTADOS / POSIBLE ERROR DE DIGITACION ({cant})\n", "titulo_naranja")
        resultado_area.insert(tk.END, "Estos archivos existen en la carpeta pero NO están en tu lista.\n", "normal_italic")
        
        header_tabla = f"{'SUMINISTRO DETECTADO':<25} | {'NOMBRE REAL DEL ARCHIVO'}\n"
        resultado_area.insert(tk.END, header_tabla, "tabla_header")
        resultado_area.insert(tk.END, "-"*100 + "\n", "normal")
        
        for sum_sobra in sorted(list(sobrantes)):
            nombre_real = mapa_archivos_extra.get(sum_sobra, "N/A")
            linea = f"{sum_sobra:<25} | {nombre_real}\n"
            resultado_area.insert(tk.END, linea, "texto_sobra")
        resultado_area.insert(tk.END, "\n")
    else:
         if not faltantes:
             resultado_area.insert(tk.END, "[OK] CARPETA LIMPIA: No hay archivos extraños.\n", "titulo_verde")

    if not faltantes and not sobrantes:
        messagebox.showinfo("Excelente", "Todo cuadra perfectamente.")
    elif faltantes or sobrantes:
        messagebox.showwarning("Atención", "Se encontraron discrepancias. Revise el reporte.")

    resultado_area.config(state="disabled")

def seleccionar_nueva_ruta():
    global ruta_actual_global
    ruta = filedialog.askdirectory(title="Seleccionar directorio raíz")
    if ruta:
        ruta_actual_global = ruta
        ejecutar_analisis(ruta)
        btn_resync.config(state="normal", bg=COLOR_BTN_SECUNDARIO)

def resincronizar():
    if ruta_actual_global:
        ejecutar_analisis(ruta_actual_global)
    else:
        messagebox.showwarning("Acción Requerida", "Primero debe seleccionar una carpeta inicial.")

# --- Interfaz Gráfica Responsive (Grid Layout) ---

ventana = tk.Tk()
ventana.title("Auditor de Archivos")
ventana.geometry("900x700")
ventana.configure(bg=COLOR_FONDO)

# Configuración de pesos para Responsive (Grid)
# Columna 0 se expandirá horizontalmente
ventana.columnconfigure(0, weight=1) 
# Fila 1 (Input) y Fila 4 (Output) se expandirán verticalmente
ventana.rowconfigure(1, weight=1) 
ventana.rowconfigure(4, weight=2) # El output crece más que el input

font_bold = font.Font(family="Segoe UI", size=10, weight="bold")

# 1. Etiqueta Input
lbl_input = tk.Label(ventana, text="1. Pegar Lista (Col 1: OC | Col 2: Suministro):", 
         font=font_bold, bg=COLOR_FONDO, fg="#333")
lbl_input.grid(row=0, column=0, sticky="w", padx=20, pady=(15, 5))

# 2. Área de Texto Input (Expandible)
text_area = scrolledtext.ScrolledText(ventana, bg=COLOR_TEXTO_BG, font=FUENTE_MONOSPACE, relief="flat", borderwidth=1)
text_area.grid(row=1, column=0, sticky="nsew", padx=20) # nsew = Norte, Sur, Este, Oeste (Expandir todo)

# 3. Frame de Botones
frame_botones = tk.Frame(ventana, bg=COLOR_FONDO)
frame_botones.grid(row=2, column=0, pady=15)

btn_audit = tk.Button(frame_botones, text="AUDITAR CARPETA", command=seleccionar_nueva_ruta, 
          bg=COLOR_BTN_PRIMARIO, fg="white", font=font_bold, padx=25, pady=8, bd=0, cursor="hand2")
btn_audit.pack(side=tk.LEFT, padx=10)

btn_resync = tk.Button(frame_botones, text="ACTUALIZAR / RE-SCAN", command=resincronizar, 
                       bg="#cccccc", fg="white", font=font_bold, padx=25, pady=8, bd=0, state="disabled", cursor="hand2")
btn_resync.pack(side=tk.LEFT, padx=10)

# 4. Etiqueta Output
lbl_output = tk.Label(ventana, text="Informe de Resultados:", font=font_bold, bg=COLOR_FONDO, fg="#333")
lbl_output.grid(row=3, column=0, sticky="w", padx=20, pady=(5, 5))

# 5. Área de Texto Output (Expandible)
resultado_area = scrolledtext.ScrolledText(ventana, bg="#ffffff", font=FUENTE_MONOSPACE, relief="flat", borderwidth=1)
resultado_area.grid(row=4, column=0, sticky="nsew", padx=20, pady=(0, 20))

# --- Configuración de Tags ---
resultado_area.tag_config("header_principal", foreground="black", font=("Segoe UI", 12, "bold"))
resultado_area.tag_config("normal", foreground="#333333")
resultado_area.tag_config("normal_italic", foreground="#555555", font=("Segoe UI", 9, "italic"))
resultado_area.tag_config("tabla_header", foreground="black", font=("Consolas", 10, "bold"), background="#e9ecef")
resultado_area.tag_config("titulo_rojo", foreground="#dc3545", font=("Segoe UI", 11, "bold")) 
resultado_area.tag_config("texto_falta", foreground="#dc3545") 
resultado_area.tag_config("titulo_naranja", foreground="#d35400", font=("Segoe UI", 11, "bold"))
resultado_area.tag_config("texto_sobra", foreground="#d35400")
resultado_area.tag_config("titulo_verde", foreground="#28a745", font=("Segoe UI", 11, "bold"))

ventana.mainloop()