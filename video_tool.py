import os
import threading
from tkinter import filedialog, messagebox, IntVar, StringVar
from tkinter import ttk
from moviepy import VideoFileClip

# Usar ttkbootstrap solo para el tema (sin argumentos problemáticos)
try:
    import ttkbootstrap as tb
    from ttkbootstrap.constants import *
    USE_BOOTSTRAP = True
except ImportError:
    print("Instala ttkbootstrap: pip install ttkbootstrap")
    exit(1)

# ============================================================
# FUNCIONES DE CONVERSIÓN
# ============================================================

def convertir_video(input_path, output_path, resolucion, status_callback):
    try:
        clip = VideoFileClip(input_path)
        if resolucion and resolucion != "original":
            ancho, alto = map(int, resolucion.split('x'))
            original_w, original_h = clip.size
            ratio = min(ancho / original_w, alto / original_h)
            new_size = (int(original_w * ratio), int(original_h * ratio))
            clip = clip.resized(new_size)
        status_callback("Convirtiendo video... 🔄")
        clip.write_videofile(output_path, codec='libx264', audio_codec='aac', logger=None)
        status_callback("✅ Conversión completada")
        return True
    except Exception as e:
        status_callback(f"❌ Error: {str(e)}")
        return False
    finally:
        if 'clip' in locals():
            clip.close()

def extraer_audio(input_path, output_audio, status_callback):
    try:
        clip = VideoFileClip(input_path)
        if clip.audio is None:
            status_callback("❌ El video no tiene pista de audio.")
            return False
        status_callback("Extrayendo audio... 🎵")
        clip.audio.write_audiofile(output_audio, logger=None)
        status_callback("✅ Audio extraído correctamente")
        return True
    except Exception as e:
        status_callback(f"❌ Error: {str(e)}")
        return False
    finally:
        if 'clip' in locals():
            clip.close()

def estimar_tamano_video(duracion_segundos, resolucion_str):
    bitrates_referencia = {
        "original": 0,
        "854x480": 2_000_000,
        "1280x720": 2_500_000,
        "1920x1080": 5_000_000
    }
    bitrate = bitrates_referencia.get(resolucion_str, 2_500_000)
    if bitrate == 0:
        return None
    tamano_mb = (bitrate * duracion_segundos) / (8 * 1024 * 1024)
    return round(tamano_mb, 1)

# ============================================================
# CLASE PRINCIPAL (SIN ERRORES DE PADDING NI SIZE)
# ============================================================

class FuturisticVideoConverter:
    def __init__(self):
        self.root = tb.Window(themename="cyborg")
        self.root.title("⚡ NEO CONVERTER - Video & Audio")
        self.root.geometry("950x700")
        self.root.minsize(800, 600)

        # Variables
        self.input_file = StringVar()
        self.output_file = StringVar()
        self.conversion_tipo = StringVar(value="video")
        self.resolucion_real = StringVar(value="1280x720")
        self.resolucion_amigable = StringVar(value="720p (1280x720)")
        self.formato_video = StringVar(value="mp4")
        self.formato_audio = StringVar(value="mp3")
        self.duracion_actual = 0.0

        self.res_map = {
            "original": "original",
            "480p (854x480)": "854x480",
            "720p (1280x720)": "1280x720",
            "1080p (1920x1080)": "1920x1080"
        }

        self.crear_ui()

    def crear_ui(self):
        # Contenedor principal
        main_container = tb.Frame(self.root, padding=20)
        main_container.pack(fill=BOTH, expand=YES)

        # Header
        header = tb.Frame(main_container)
        header.pack(fill=X, pady=(0, 20))
        tb.Label(header, text="⚡ NEO CONVERTER", font=("Orbitron", 24, "bold"), bootstyle="inverse-primary").pack(side=LEFT)
        tb.Label(header, text="v2.0", font=("Orbitron", 10), bootstyle="secondary").pack(side=LEFT, padx=10)

        # Grid dos columnas
        left_col = tb.Frame(main_container)
        left_col.pack(side=LEFT, fill=BOTH, expand=YES, padx=(0, 10))
        right_col = tb.Frame(main_container)
        right_col.pack(side=RIGHT, fill=BOTH, expand=YES, padx=(10, 0))

        # ========== COLUMNA IZQUIERDA ==========
        # ORIGEN
        card_input = ttk.LabelFrame(left_col, text="📁 ORIGEN")
        card_input.pack(fill=X, pady=10)
        inner_input = tb.Frame(card_input)
        inner_input.pack(fill=BOTH, expand=YES, padx=10, pady=10)
        tb.Entry(inner_input, textvariable=self.input_file, state="readonly", font=("Consolas", 10), width=50).pack(fill=X, pady=(0,10))
        tb.Button(inner_input, text="🔍 SELECCIONAR VIDEO", command=self.seleccionar_entrada, bootstyle="primary-outline").pack(fill=X)

        # OPERACIÓN
        card_tipo = ttk.LabelFrame(left_col, text="🎯 OPERACIÓN")
        card_tipo.pack(fill=X, pady=10)
        inner_tipo = tb.Frame(card_tipo)
        inner_tipo.pack(fill=BOTH, expand=YES, padx=10, pady=10)
        btn_frame = tb.Frame(inner_tipo)
        btn_frame.pack()
        self.btn_video = tb.Button(btn_frame, text="🎞️ VIDEO", command=lambda: self.set_tipo("video"), bootstyle="primary", width=12)
        self.btn_video.pack(side=LEFT, padx=5)
        self.btn_audio = tb.Button(btn_frame, text="🎵 AUDIO", command=lambda: self.set_tipo("audio"), bootstyle="secondary", width=12)
        self.btn_audio.pack(side=LEFT, padx=5)

        # VIDEO OPCIONES
        self.video_card = ttk.LabelFrame(left_col, text="🎛️ CONFIGURACIÓN VIDEO")
        inner_video = tb.Frame(self.video_card)
        inner_video.pack(fill=BOTH, expand=YES, padx=10, pady=10)
        tb.Label(inner_video, text="Formato:").pack(anchor=W)
        formato_combo = tb.Combobox(inner_video, textvariable=self.formato_video, values=["mp4", "avi", "mkv", "mov"], state="readonly")
        formato_combo.pack(fill=X, pady=(0,10))
        tb.Label(inner_video, text="Resolución:").pack(anchor=W)
        res_combo = tb.Combobox(inner_video, textvariable=self.resolucion_amigable, values=list(self.res_map.keys()), state="readonly")
        res_combo.pack(fill=X)
        res_combo.bind('<<ComboboxSelected>>', self.on_resolucion_cambiada)
        self.video_card.pack(fill=X, pady=10)

        # AUDIO OPCIONES (oculto)
        self.audio_card = ttk.LabelFrame(left_col, text="🎛️ CONFIGURACIÓN AUDIO")
        inner_audio = tb.Frame(self.audio_card)
        inner_audio.pack(fill=BOTH, expand=YES, padx=10, pady=10)
        tb.Label(inner_audio, text="Formato:").pack(anchor=W)
        audio_combo = tb.Combobox(inner_audio, textvariable=self.formato_audio, values=["mp3", "wav", "aac", "ogg"], state="readonly")
        audio_combo.pack(fill=X)
        self.audio_card.pack_forget()

        # DESTINO
        card_output = ttk.LabelFrame(left_col, text="💾 DESTINO")
        card_output.pack(fill=X, pady=10)
        inner_out = tb.Frame(card_output)
        inner_out.pack(fill=BOTH, expand=YES, padx=10, pady=10)
        tb.Entry(inner_out, textvariable=self.output_file, state="readonly", font=("Consolas", 10), width=50).pack(fill=X, pady=(0,10))
        tb.Button(inner_out, text="💿 SELECCIONAR DESTINO", command=self.seleccionar_salida, bootstyle="primary-outline").pack(fill=X)

        # ========== COLUMNA DERECHA ==========
        # INFO ARCHIVO
        info_card = ttk.LabelFrame(right_col, text="ℹ️ INFO DEL ARCHIVO")
        info_card.pack(fill=X, pady=10)
        inner_info = tb.Frame(info_card)
        inner_info.pack(fill=BOTH, expand=YES, padx=10, pady=10)
        self.duracion_label = tb.Label(inner_info, text="Duración: --", font=("Consolas", 12))
        self.duracion_label.pack(anchor=W)
        self.tamano_label = tb.Label(inner_info, text="Tamaño estimado: -- MB", font=("Consolas", 12))
        self.tamano_label.pack(anchor=W)

        # PROGRESO
        status_card = ttk.LabelFrame(right_col, text="⚡ PROGRESO")
        status_card.pack(fill=BOTH, expand=YES, pady=10)
        inner_status = tb.Frame(status_card)
        inner_status.pack(fill=BOTH, expand=YES, padx=10, pady=10)
        self.progress = tb.Progressbar(inner_status, bootstyle="success-striped", mode="indeterminate")
        self.progress.pack(fill=X, pady=10)
        self.status_label = tb.Label(inner_status, text="Esperando acción...", font=("Consolas", 10))
        self.status_label.pack(anchor=W)

        # BOTÓN CONVERTIR (sin size="lg")
        self.convert_btn = tb.Button(right_col, text="🚀 CONVERTIR AHORA", command=self.iniciar_conversion, bootstyle="success")
        self.convert_btn.pack(pady=20, fill=X)
        # Efecto hover
        self.convert_btn.bind("<Enter>", lambda e: self.convert_btn.config(bootstyle="success-outline"))
        self.convert_btn.bind("<Leave>", lambda e: self.convert_btn.config(bootstyle="success"))

        self.actualizar_opciones_ui()

    def set_tipo(self, tipo):
        self.conversion_tipo.set(tipo)
        if tipo == "video":
            self.btn_video.config(bootstyle="primary")
            self.btn_audio.config(bootstyle="secondary")
            self.video_card.pack(fill=X, pady=10)
            self.audio_card.pack_forget()
            self.actualizar_estimacion()
        else:
            self.btn_video.config(bootstyle="secondary")
            self.btn_audio.config(bootstyle="primary")
            self.video_card.pack_forget()
            self.audio_card.pack(fill=X, pady=10)
            self.tamano_label.config(text="Solo para video")
        self.actualizar_nombre_salida()

    def actualizar_opciones_ui(self):
        self.set_tipo(self.conversion_tipo.get())

    def on_resolucion_cambiada(self, event=None):
        amigable = self.resolucion_amigable.get()
        real = self.res_map.get(amigable, "1280x720")
        self.resolucion_real.set(real)
        self.actualizar_estimacion()

    def seleccionar_entrada(self):
        archivo = filedialog.askopenfilename(
            title="Selecciona un video",
            filetypes=[("Archivos de video", "*.mp4 *.avi *.mov *.mkv *.flv *.wmv"), ("Todos", "*.*")]
        )
        if archivo:
            self.input_file.set(archivo)
            self.actualizar_nombre_salida()
            self.actualizar_info_video()

    def seleccionar_salida(self):
        if self.conversion_tipo.get() == "video":
            extension = self.formato_video.get()
            tipos = [(f"Video {extension.upper()}", f"*.{extension}"), ("Todos", "*.*")]
        else:
            extension = self.formato_audio.get()
            tipos = [(f"Audio {extension.upper()}", f"*.{extension}"), ("Todos", "*.*")]
        archivo = filedialog.asksaveasfilename(defaultextension=f".{extension}", filetypes=tipos)
        if archivo:
            self.output_file.set(archivo)

    def actualizar_nombre_salida(self):
        if not self.input_file.get():
            return
        base = os.path.splitext(self.input_file.get())[0]
        if self.conversion_tipo.get() == "video":
            ext = self.formato_video.get()
            sugerido = f"{base}_convertido.{ext}"
        else:
            ext = self.formato_audio.get()
            sugerido = f"{base}.{ext}"
        self.output_file.set(sugerido)

    def actualizar_info_video(self):
        input_path = self.input_file.get()
        if not input_path or not os.path.exists(input_path):
            return
        try:
            clip = VideoFileClip(input_path)
            duracion = clip.duration
            clip.close()
            self.duracion_actual = duracion
            minutos = int(duracion // 60)
            segundos = int(duracion % 60)
            self.duracion_label.config(text=f"Duración: {minutos}:{segundos:02d}")
            self.actualizar_estimacion()
        except Exception as e:
            self.duracion_label.config(text="Duración: error")
            self.tamano_label.config(text="Tamaño estimado: --")

    def actualizar_estimacion(self):
        if self.duracion_actual <= 0:
            return
        if self.conversion_tipo.get() != "video":
            self.tamano_label.config(text="Solo para conversión de video")
            return
        resol_real = self.resolucion_real.get()
        if resol_real == "original":
            self.tamano_label.config(text="Tamaño estimado: N/A (original)")
            return
        tam = estimar_tamano_video(self.duracion_actual, resol_real)
        if tam is not None:
            self.tamano_label.config(text=f"Tamaño estimado: ~{tam} MB")
        else:
            self.tamano_label.config(text="Tamaño estimado: --")

    def iniciar_conversion(self):
        if not self.input_file.get():
            messagebox.showerror("Error", "Selecciona un video de entrada.")
            return
        if not self.output_file.get():
            messagebox.showerror("Error", "Indica dónde guardar el archivo de salida.")
            return
        if not os.path.exists(self.input_file.get()):
            messagebox.showerror("Error", "El archivo de entrada no existe.")
            return

        self.convert_btn.config(state=DISABLED, bootstyle="secondary")
        self.progress.start()
        self.status_label.config(text="Procesando... 🚀")

        hilo = threading.Thread(target=self.procesar, daemon=True)
        hilo.start()

    def procesar(self):
        input_path = self.input_file.get()
        output_path = self.output_file.get()
        tipo = self.conversion_tipo.get()

        def actualizar_estado(texto):
            self.status_label.config(text=texto)

        exito = False
        if tipo == "video":
            resol = self.resolucion_real.get()
            exito = convertir_video(input_path, output_path, resol, actualizar_estado)
        else:
            exito = extraer_audio(input_path, output_path, actualizar_estado)

        self.root.after(0, self.conversion_terminada, exito, output_path)

    def conversion_terminada(self, exito, output_path):
        self.progress.stop()
        self.convert_btn.config(state=NORMAL, bootstyle="success")
        if exito:
            messagebox.showinfo("Éxito", f"Operación completada.\n{output_path}")
            self.status_label.config(text="✅ Listo. ¡Conversión exitosa!")
        else:
            messagebox.showerror("Error", "Ocurrió un error. Revisa el mensaje en la parte inferior.")
            self.status_label.config(text="❌ Error en la conversión")

    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    app = FuturisticVideoConverter()
    app.run()