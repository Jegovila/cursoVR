# Visión Estéreo y Estimación Métrica de Profundidad (OpenCV)

Pipeline completo en Python y OpenCV para calibración de cámaras estéreo, rectificación epipolar, generación de mapas de disparidad (`StereoSGBM`) y triangulación métrica 3D en tiempo real utilizando la matriz de reproyección $\mathbf{Q}$.

---

## Estructura del Repositorio

| Archivo | Descripción |
| :--- | :--- |
| **`calibration_images.py`** | Captura pares sincronizados de imágenes del tablero de ajedrez desde ambas cámaras y los guarda en las carpetas `I/` (izquierda) y `D/` (derecha). |
| **`stereo_calibration.py`** | Calibra individualmente cada cámara, calcula la rotación ($\mathbf{R}$) y traslación ($\mathbf{T}$) entre ellas, genera los mapas de rectificación epipolar y exporta la matriz $\mathbf{Q}$ hacia `stereoMap.xml`. |
| **`stereoMap.xml`** | Archivo de configuración generado automáticamente con las tablas de remapeo (`stereoMapL_x/y`, `stereoMapR_x/y`) y la matriz $\mathbf{Q}$ calibrada en milímetros. |
| **`calibration.py`** | Módulo auxiliar que carga `stereoMap.xml` desde la ruta local del proyecto y expone la función `undistortRectify()` junto con la matriz `Q`. |
| **`depthMap.py`** | Versión mínima del mapa de disparidad en tiempo real con `StereoSGBM` (sin controles ni sobrecarga visual, ideal para demostración base). |
| **`depthMap_distance.py`** | Versión interactiva con *trackbars* para ajustar `StereoSGBM`, líneas guía epipolares horizontales y medición de coordenadas métricas $(X, Y, Z)$ mediante clic del ratón. |
| **`stereoVision.py`** | Detección facial en tiempo real con MediaPipe sobre las vistas rectificadas y cálculo de distancia métrica $Z$ al rostro mediante `cv2.perspectiveTransform` y `Q`. |
| **`triangulation.py`** | Implementación didáctica de la fórmula geométrica ideal $Z = \frac{B \cdot f}{d}$. Se conserva como referencia teórica en clase; en los scripts principales fue reemplazada por la reproyección matricial con `Q`. |

---

## Requisitos

```bash
pip install opencv-python numpy mediapipe