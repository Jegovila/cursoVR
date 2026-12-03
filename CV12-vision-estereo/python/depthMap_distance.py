import cv2
import numpy as np
import calibration

punto_clic = None

def nothing(x):
    pass

def manejar_clic(event, x, y, flags, param):
    global punto_clic
    if event == cv2.EVENT_LBUTTONDOWN:
        punto_clic = (x, y)
    elif event == cv2.EVENT_RBUTTONDOWN:
        punto_clic = None  # Clic derecho borra el marcador

def crear_vista_epipolar(fixed_left, fixed_right, mostrar_lineas=True, paso=40):
    """Une ambas vistas rectificadas y traza líneas epipolares horizontales."""
    vista_par = np.hstack((fixed_left, fixed_right))
    if not mostrar_lineas:
        return vista_par

    alto, ancho_total = vista_par.shape[:2]
    # Colores alternados para distinguir fácilmente filas contiguas en clase
    colores = [(0, 255, 0), (0, 220, 255)]

    for idx, y in enumerate(range(paso, alto, paso)):
        color = colores[idx % len(colores)]
        cv2.line(vista_par, (0, y), (ancho_total, y), color, 1)
        cv2.putText(vista_par, f"y={y}", (8, y - 4),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1, cv2.LINE_AA)

    # Línea divisoria central entre cámara izquierda y derecha
    cv2.line(vista_par, (ancho_total // 2, 0), (ancho_total // 2, alto), (255, 255, 255), 1)
    return vista_par

# Abrir cámaras y forzar MJPG para evitar saturación en el bus USB
cap_right = cv2.VideoCapture(3, cv2.CAP_DSHOW)
cap_left = cv2.VideoCapture(1, cv2.CAP_DSHOW)

for cap in (cap_right, cap_left):
    cap.set(cv2.CAP_PROP_AUTOFOCUS, 2)
    cap.set(28, 0)

# Ventanas y controles interactivos
cv2.namedWindow('Disparidad (Color)')
cv2.setMouseCallback('Disparidad (Color)', manejar_clic)

cv2.namedWindow('Controles', cv2.WINDOW_NORMAL)
cv2.resizeWindow('Controles', 420, 200)
cv2.createTrackbar('numDisparities', 'Controles', 10, 16, nothing)  # 10 * 16 = 160 px (desde ~69 cm)
cv2.createTrackbar('blockSize', 'Controles', 2, 10, nothing)        # 2 * 2 + 3 = 7
cv2.createTrackbar('uniquenessRatio', 'Controles', 12, 50, nothing)
cv2.createTrackbar('speckleWindow', 'Controles', 50, 100, nothing)

stereoMatcher = cv2.StereoSGBM_create(
    minDisparity=0,
    numDisparities=160,
    blockSize=7,
    disp12MaxDiff=1,
    speckleRange=32,
    mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY
)

mostrar_epipolares = True
while cap_right.isOpened() and cap_left.isOpened():
    cap_right.grab()
    cap_left.grab()
    succes_right, frame_right = cap_right.retrieve()
    succes_left, frame_left = cap_left.retrieve()

    if not (succes_right and succes_left):
        continue

    # Actualizar parámetros desde los trackbars de forma segura
    num_disp = max(1, cv2.getTrackbarPos('numDisparities', 'Controles')) * 16
    block_size = cv2.getTrackbarPos('blockSize', 'Controles') * 2 + 3
    uniqueness = cv2.getTrackbarPos('uniquenessRatio', 'Controles')
    speckle_win = cv2.getTrackbarPos('speckleWindow', 'Controles') * 2

    stereoMatcher.setNumDisparities(num_disp)
    stereoMatcher.setBlockSize(block_size)
    stereoMatcher.setP1(8 * 1 * block_size**2)
    stereoMatcher.setP2(32 * 1 * block_size**2)
    stereoMatcher.setUniquenessRatio(uniqueness)
    stereoMatcher.setSpeckleWindowSize(speckle_win)

    # Rectificación
    fixedRight, fixedLeft = calibration.undistortRectify(frame_right, frame_left)

    grayLeft = cv2.cvtColor(fixedLeft, cv2.COLOR_BGR2GRAY)
    grayRight = cv2.cvtColor(fixedRight, cv2.COLOR_BGR2GRAY)

    # Disparidad entera (multiplicada por 16)
    disparity = stereoMatcher.compute(fixedLeft, fixedRight)

    # Disparidad real en píxeles (float32) y reproyección 3D con la matriz Q
    disp_real = disparity.astype(np.float32) / 16.0
    puntos_3D = cv2.reprojectImageTo3D(disp_real, calibration.Q)

    # Aqui la vista epipolar
    vista_rectificada = crear_vista_epipolar(fixedLeft, fixedRight, mostrar_epipolares, paso=40)
    cv2.imshow("Rectificadas (Izq | Der)", vista_rectificada)

    tecla = cv2.waitKey(1) & 0xFF
    if tecla == ord('q'):
        break
    elif tecla == ord('l'):
        mostrar_epipolares = not mostrar_epipolares


    # Mapa de color para visualización
    disp_vis = cv2.normalize(disparity, None, alpha=0, beta=255,
                             norm_type=cv2.NORM_MINMAX, dtype=cv2.CV_8U)
    disp_color = cv2.applyColorMap(disp_vis, cv2.COLORMAP_JET)

    # Medición al hacer clic en 'Disparidad (Color)'
    if punto_clic is not None:
        cx, cy = punto_clic
        alto, ancho = disp_real.shape

        if 0 <= cy < alto and 0 <= cx < ancho:
            # Vecindad 5x5 para evitar lecturas erróneas por un píxel con ruido
            y0, y1 = max(0, cy - 2), min(alto, cy + 3)
            x0, x1 = max(0, cx - 2), min(ancho, cx + 3)

            ventana_disp = disp_real[y0:y1, x0:x1]
            ventana_3D = puntos_3D[y0:y1, x0:x1]
            mascara_valida = (ventana_disp > 0) & np.isfinite(ventana_3D[:, :, 2])

            # Dibujar mira tanto en disparidad como en la cámara izquierda (comparten coordenadas)
            cv2.drawMarker(disp_color, (cx, cy), (255, 255, 255), cv2.MARKER_CROSS, 16, 2)
            cv2.drawMarker(fixedLeft, (cx, cy), (0, 255, 0), cv2.MARKER_CROSS, 16, 2)

            if np.any(mascara_valida):
                X_med = np.median(ventana_3D[mascara_valida, 0])
                Y_med = np.median(ventana_3D[mascara_valida, 1])
                Z_med = np.median(ventana_3D[mascara_valida, 2])

                texto_z = f"Z: {Z_med:.1f} (X:{X_med:.0f}, Y:{Y_med:.0f})"
                pos_texto = (min(cx + 12, ancho - 260), max(cy - 12, 25))
                cv2.putText(disp_color, texto_z, pos_texto,
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            else:
                cv2.putText(disp_color, "Sin disparidad valida", (cx + 12, max(cy - 12, 25)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (200, 200, 200), 2)

    par_rectificado = np.hstack((fixedLeft, fixedRight))

    cv2.imshow('Disparidad (Color)', disp_color)
    cv2.imshow('Rectificadas (Izq | Der)', par_rectificado)

    #if cv2.waitKey(1) & 0xFF == ord('q'):
    #    break

cap_right.release()
cap_left.release()
cv2.destroyAllWindows()