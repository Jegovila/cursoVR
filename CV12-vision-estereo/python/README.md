# Visión Estéreo y Estimación Métrica de Profundidad (OpenCV)

Pipeline completo en Python y OpenCV para calibración de cámaras estéreo, rectificación epipolar, generación de mapas de disparidad (`StereoSGBM`) y triangulación métrica 3D en tiempo real utilizando la matriz de reproyección $\mathbf{Q}$.

---

## Estructura del Repositorio

| Archivo | Descripción |
| :--- | :--- |
| **`calibration_images.py`** | Captura pares sincronizados de imágenes del tablero de ajedrez desde ambas cámaras y los guarda en las carpetas izquierda y derecha. |
| **`stereo_calibration.py`** | Calibra individualmente cada cámara, calcula la rotación ($\mathbf{R}$) y traslación ($\mathbf{T}$) entre ellas, genera los mapas de rectificación epipolar y exporta la matriz $\mathbf{Q}$ hacia `stereoMap.xml`. |
| **`stereoMap.xml`** | Archivo de configuración generado automáticamente con las tablas de remapeo (`stereoMapL_x/y`, `stereoMapR_x/y`) y la matriz $\mathbf{Q}$ calibrada en milímetros. |
| **`calibration.py`** | Módulo auxiliar que carga `stereoMap.xml` desde la ruta local del proyecto y expone la función `undistortRectify()` junto con la matriz `Q`. |
| **`depthMap.py`** | Versión mínima del mapa de disparidad en tiempo real con `StereoSGBM` (sin controles ni sobrecarga visual, ideal para demostración base). |
| **`depthMap_distance.py`** | Versión interactiva con *trackbars* para ajustar `StereoSGBM`, líneas guía epipolares horizontales y medición de coordenadas métricas $(X, Y, Z)$ mediante clic del ratón. |
| **`stereoVision.py`** | Detección facial en tiempo real con MediaPipe sobre las vistas rectificadas y cálculo de distancia métrica $Z$ al rostro mediante `cv2.perspectiveTransform` y `Q`. |
| **`triangulation.py`** | Implementación didáctica de la fórmula geométrica ideal $Z = \frac{B \cdot f}{d}$. Se conserva como referencia teórica en clase; en los scripts principales fue reemplazada por la reproyección matricial con `Q`. |

---

## Flujo de Ejecución Paso a Paso

### Paso 0: Preparación del entorno y hardware
1. **Ubicación en disco local:** Clona o copia el proyecto en un disco local (`C:/` o `D:/`). Evita carpetas sincronizadas en la nube (como Google Drive o OneDrive), ya que su caché puede servir versiones desactualizadas de `stereoMap.xml`.
2. **Montaje rígido:** Fija ambas cámaras sobre un soporte rígido. Si las cámaras se mueven o giran entre sí después de calibrar, deberás repetir el proceso.
3. **Tablero de calibración:** Imprime un tablero de ajedrez, por ejemplo de **`6x5` esquinas internas** (`7x6` cuadros) sobre una superficie plana y rígida (se recomienda dimensión par x impar). Mide con regla o vernier el lado exacto de cada cuadro (`27.0 mm`) y verifica que coincida con `tamano_cuadro_mm` en `stereo_calibration.py`.
4. **Identificación de índices USB:** Verifica en el código que `cap_left` y `cap_right` correspondan físicamente a la cámara izquierda y derecha vistas desde atrás de las cámaras hacia la escena. El enfoque automático se desactiva por código (`CAP_PROP_AUTOFOCUS` / propiedad `28`) para mantener fija la distancia focal $f$.

---

### Paso 1: Captura de imágenes del tablero (`calibration_images.py`)
1. Asegúrate de tener las carpetas `Izquierda` y `Derecha` dentro de la carpeta del proyecto (vacías si vas a realizar una calibración nueva).
2. Ejecuta el script de captura:
   ```bash
   python calibration_images.py
   ```
3. Toma entre **15 y 25 pares de fotografías** siguiendo estas reglas:
   * El tablero debe verse **completo** en ambas cámaras al mismo tiempo.
   * Cubre tanto el centro como las cuatro esquinas del encuadre.
   * Varía la inclinación (giros en pitch, yaw y roll) y la distancia respecto a las cámaras (por ejemplo, entre `40 cm` y `1.5 m`).
   * Mantén el tablero quieto al capturar cada par para evitar desenfoque por movimiento.

---

### Paso 2: Calibración y rectificación estéreo (`stereo_calibration.py`)
1. Ejecuta el script de calibración:
   ```bash
   python stereo_calibration.py
   ```
2. El programa detectará las esquinas con precisión subpíxel (`cornerSubPix`), calibrará cada cámara por separado (`calibrateCamera`), calculará la geometría estéreo (`stereoCalibrate` con `CALIB_FIX_INTRINSIC`), generará la rectificación (`stereoRectify` con `alpha=0.85`) y guardará `stereoMap.xml`.
3. **Validación obligatoria en consola antes de continuar:**
   * **Errores RMS:** Los errores de reproyección individual (`RMS Izq`, `RMS Der`) y `RMS Estéreo` deben ser bajos ($\le 1.0\text{ px}$; idealmente $< 0.6\text{ px}$).
   * **Traslación $\mathbf{T}$:** La magnitud de $T_x$ en milímetros debe coincidir con la separación física medida entre los centros de ambas lentes (ej. $\approx 94.5\text{ mm}$), con valores pequeños en $T_y$ y $T_z$.
   * **Matriz $\mathbf{Q}$:** Verifica que la focal `Q[2, 3]` tenga un valor natural para `640x480` ($\approx 550\text{–}650\text{ px}$), que el centro óptico esté cerca de `(320, 240)` y que `-1 / Q[3, 2]` coincida con la distancia base $B$.

---

### Paso 3: Verificación visual de alineación epipolar
1. Ejecuta la interfaz interactiva:
   ```bash
   python depthMap_distance.py
   ```
2. **Prueba de lado izquierdo/derecho:** Tapa con la mano el lente físico izquierdo; en la ventana `Rectificadas (Izq | Der)` debe oscurecerse la mitad izquierda.
3. **Prueba de líneas epipolares:** Con las líneas horizontales activadas (tecla `l`), sostén el tablero o un objeto con esquinas definidas frente a las cámaras. Cualquier punto en la vista izquierda debe quedar exactamente sobre la **misma fila horizontal (`y`)** en la vista derecha ($y_L = y_R$).

---

### Paso 4: Ejecución de aplicaciones de profundidad
Una vez validado `stereoMap.xml`, puedes ejecutar cualquiera de los tres módulos en tiempo real:

1. **Mapa de disparidad básico (demostración limpia):**
   ```bash
   python depthMap.py
   ```
   Muestra únicamente las vistas rectificadas y el mapa de disparidad coloreado (`COLORMAP_JET`) con parámetros fijos de `StereoSGBM`.

2. **Medición métrica 3D interactiva:**
   ```bash
   python depthMap_distance.py
   ```
   * **Trackbars (`Controles`):** Permiten ajustar en vivo `numDisparities`, `blockSize`, `uniquenessRatio` y `speckleWindow`.
   * **Clic izquierdo** sobre `Disparidad (Color)`: Calcula y muestra las coordenadas métricas $(X, Y, Z)$ en milímetros sobre una vecindad $5\times 5$.
   * **Clic derecho:** Borra el marcador de medición.
   * **Tecla `l`:** Enciende o apaga las líneas guía epipolares horizontales.
   * **Tecla `q`:** Cierra la aplicación.

3. **Detección y distancia métrica a rostros (MediaPipe):**
   ```bash
   python stereoVision.py
   ```
   Detecta el rostro sobre ambas imágenes rectificadas, calcula la disparidad entre sus centroides ($d = x_L - x_R$) y triangula la distancia real $Z$ en centímetros mediante `cv2.perspectiveTransform(..., calibration.Q)`.

---

## Notas Técnicas y Solución de Problemas

* **Orden físico de las cámaras (Izquierda vs. Derecha):**
  En Windows (`cv2.CAP_DSHOW`), los índices USB (`1` y `3`) pueden intercambiarse al desconectar o cambiar las cámaras de puerto. `StereoSGBM` requiere estrictamente `(grayLeft, grayRight)` en ese orden; si se invierten, las disparidades cercanas se vuelven negativas y la profundidad $Z$ fallará o aumentará al acercar un objeto.
* **Matrices intrínsecas en rectificación estéreo:**
  No se debe llamar a `cv2.getOptimalNewCameraMatrix()` antes de `cv2.stereoCalibrate()` o `cv2.stereoRectify()`, ya que `stereoRectify()` realiza su propio reescalado mediante `alpha` (`rectifyScale`). Hacerlo dos veces deforma la perspectiva y altera la distancia focal de `Q`.
* **Geometría del tablero (par × impar):**
  Se utiliza un patrón de `6x5` esquinas internas (par × impar) para evitar que `cv2.findChessboardCorners()` invierta $180^\circ$ el orden de detección en una de las vistas.
* **Zona ciega cercana ($Z_{\min}$):**
  Para una línea base $B \approx 94.5\text{ mm}$, focal $f \approx 600\text{ px}$ y `numDisparities = 160`, la distancia mínima medible es:
  $$Z_{\min} = \frac{f \cdot B}{d_{\max}} \approx 35\text{ cm}$$
  Los objetos situados más cerca de $Z_{\min}$ superan el rango máximo de búsqueda horizontal y no generan disparidad válida.

## Requisitos

```bash
pip install opencv-python numpy mediapipe
