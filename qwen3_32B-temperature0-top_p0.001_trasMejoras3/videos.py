import os
from moviepy import VideoFileClip, TextClip, CompositeVideoClip, ColorClip, vfx

# --- CONFIGURACIÓN ---
CARPETA_RAIZ = "." 
RESOLUCION_FINAL = (1080, 1920) # Lienzo Vertical

# --- CONFIGURACIÓN DEL LAYOUT PERSONALIZADO ---
# Definimos alturas y anchos para filas de 2 y 3 elementos
ALTURA_FILA = 450 # 4 filas de 450px = 1800px (sobran 120px de margen)
ANCHO_W2 = RESOLUCION_FINAL[0] // 2 # Ancho para filas de 2 (540px)
ANCHO_W3 = RESOLUCION_FINAL[0] // 3 # Ancho para filas de 3 (360px)

# MAPA DE POSICIONES: Lista de tuplas (X, Y, Ancho, Alto) para cada video (q0 a q9)
# El patrón es: Fila de 2, Fila de 3, Fila de 2, Fila de 3
LAYOUT_MAP = [
    # --- Fila 1 (2 elementos: q0, q1) ---
    (0, 0, ANCHO_W2, ALTURA_FILA),           # q0
    (ANCHO_W2, 0, ANCHO_W2, ALTURA_FILA),    # q1
    # --- Fila 2 (3 elementos: q2, q3, q4) ---
    (0, ALTURA_FILA, ANCHO_W3, ALTURA_FILA), # q2
    (ANCHO_W3, ALTURA_FILA, ANCHO_W3, ALTURA_FILA),   # q3
    (ANCHO_W3*2, ALTURA_FILA, ANCHO_W3, ALTURA_FILA), # q4
    # --- Fila 3 (2 elementos: q5, q6) ---
    (0, ALTURA_FILA*2, ANCHO_W2, ALTURA_FILA),        # q5
    (ANCHO_W2, ALTURA_FILA*2, ANCHO_W2, ALTURA_FILA), # q6
    # --- Fila 4 (3 elementos: q7, q8, q9) ---
    (0, ALTURA_FILA*3, ANCHO_W3, ALTURA_FILA), # q7
    (ANCHO_W3, ALTURA_FILA*3, ANCHO_W3, ALTURA_FILA),   # q8
    (ANCHO_W3*2, ALTURA_FILA*3, ANCHO_W3, ALTURA_FILA), # q9
]

# CONFIGURACIÓN TEXTO
TAMANO_TEXTO = 50
COLOR_TEXTO = 'white'
COLOR_FONDO_TEXTO = (0,0,0, 128) 
FUENTE = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" 

def buscar_videos_todos():
    """Busca todos los videos q0-q9 y los separa en dos listas."""
    lista_pov = []
    lista_back = []

    for i in range(10):
        nombre_carpeta = f"q{i}"
        ruta_carpeta = os.path.join(CARPETA_RAIZ, nombre_carpeta)
        pov = None
        back = None
        if os.path.exists(ruta_carpeta):
            archivos = [f for f in os.listdir(ruta_carpeta) if f.endswith(".mp4")]
            for f in archivos:
                path_completo = os.path.join(ruta_carpeta, f)
                if "_back" in f: back = path_completo
                else: pov = path_completo
        
        lista_pov.append({'ruta': pov, 'label': f"q{i}"})
        lista_back.append({'ruta': back, 'label': f"q{i}"})

    return lista_pov, lista_back

def procesar_mosaico_custom(lista_info_videos, nombre_salida):
    """Crea un video mosaico usando el mapa de layout personalizado."""
    clips_preparados = []
    duraciones = []

    print(f"--- Preparando clips para {nombre_salida} ---")

    # 1. Cargar clips, redimensionar a su caja asignada y posicionar
    # Usamos enumerate(i) para saber qué índice (q0, q1...) estamos procesando
    for i, item in enumerate(lista_info_videos):
        # Si hay más videos que posiciones definidas, paramos
        if i >= len(LAYOUT_MAP): break

        ruta = item['ruta']
        label = item['label']
        # Obtenemos la configuración (X, Y, Ancho, Alto) para este índice
        pos_x, pos_y, target_w, target_h = LAYOUT_MAP[i]

        if ruta and os.path.exists(ruta):
            try:
                # Cargar video
                clip = VideoFileClip(ruta)
                
                # Redimensionar EXACTAMENTE al tamaño de la caja (puede estirar un poco)
                # para mantener la estructura de rejilla del dibujo.
                clip = clip.resized(new_size=(target_w, target_h))
                
                # Crear etiqueta de texto
                txt = (TextClip(text=label, font_size=TAMANO_TEXTO, color=COLOR_TEXTO, font=FUENTE, bg_color=COLOR_FONDO_TEXTO)
                       .with_position(("left", "top"))
                       .with_duration(clip.duration))
                
                # Combinar video + texto
                clip_compuesto = CompositeVideoClip([clip, txt])
                
                # --- ASIGNAR POSICIÓN MANUAL ---
                clip_compuesto = clip_compuesto.with_position((pos_x, pos_y))
                
                clips_preparados.append(clip_compuesto)
                duraciones.append(clip.duration)
            except Exception as e:
                print(f"Error cargando {ruta}: {e}")
                # Añadir placeholder negro si falla
                clips_preparados.append(ColorClip(size=(target_w, target_h), color=(0,0,0)).with_position((pos_x, pos_y)))
        else:
            print(f"Falta video para {label}, creando hueco negro.")
            # Crear un clip negro del tamaño exacto de esa caja y posicionarlo
            clip_negro = ColorClip(size=(target_w, target_h), color=(0,0,0)).with_position((pos_x, pos_y))
            clips_preparados.append(clip_negro)

    if not duraciones and clips_preparados:
         # Si solo hay clips negros (ningún video real cargó), poner duración por defecto
         max_duracion = 5
    elif duraciones:
         max_duracion = max(duraciones)
    else:
        print("No se encontraron elementos para procesar.")
        return

    # 2. Normalizar duraciones (Congelar el final de los cortos)
    clips_finales = []
    for clip in clips_preparados:
        # Si es un ColorClip (placeholder) no tiene duración definida al principio, asignar max
        if isinstance(clip, ColorClip) and clip.duration is None:
             clips_finales.append(clip.with_duration(max_duracion))
        elif clip.duration < max_duracion:
            padding = max_duracion - clip.duration
            # Congelar último frame y mantener posición
            last_frame = clip.to_ImageClip(duration=padding).with_start(clip.duration).with_position(clip.pos)
            clip_congelado = CompositeVideoClip([clip, last_frame]).with_position(clip.pos)
            clips_finales.append(clip_congelado)
        else:
            clips_finales.append(clip)

    # 3. Crear el Composite Final
    # Fondo negro general
    fondo = ColorClip(size=RESOLUCION_FINAL, color=(0,0,0), duration=max_duracion)
    
    # Unimos fondo + todos los clips ya posicionados manualmente
    # Nota: Ya no usamos clips_array, sino que metemos todo en una lista plana
    composite_list = [fondo] + clips_finales
    
    final_composite = CompositeVideoClip(composite_list, size=RESOLUCION_FINAL)

    # 4. Guardar
    print(f"Renderizando {nombre_salida}...")
    final_composite.write_videofile(nombre_salida, fps=24, codec="libx264", audio_codec="aac")

def main():
    listas_pov, listas_back = buscar_videos_todos()
    
    # Generar video POV con el nuevo layout
    procesar_mosaico_custom(listas_pov, "resultado_layout_pov.mp4")
    
    # Generar video BACK con el nuevo layout
    procesar_mosaico_custom(listas_back, "resultado_layout_back.mp4")

if __name__ == "__main__":
    main()