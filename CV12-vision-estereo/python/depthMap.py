import cv2
import numpy as np
import calibration

# 1. Abrir ambas cámaras (mismo orden físico que en la calibración)
cap_right = cv2.VideoCapture(3, cv2.CAP_DSHOW)
cap_left = cv2.VideoCapture(1, cv2.CAP_DSHOW)

# 2. Configurar StereoSGBM con parámetros fijos
stereo = cv2.StereoSGBM_create(
    minDisparity=0,
    numDisparities=160,   # Múltiplo de 16 (rango máximo de búsqueda horizontal)
    blockSize=7,          # Tamaño de ventana de comparación (impar: 5, 7, 9)
    P1=8 * 7**2,
    P2=32 * 7**2,
    uniquenessRatio=12,
    speckleWindowSize=100,
    speckleRange=32,
    mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY
)

while cap_right.isOpened() and cap_left.isOpened():
    cap_right.grab()
    cap_left.grab()
    succes_right, frame_right = cap_right.retrieve()
    succes_left, frame_left = cap_left.retrieve()

    if not (succes_right and succes_left):
        continue

    # 3. Corregir distorsión y rectificar epipolarmente
    fixedRight, fixedLeft = calibration.undistortRectify(frame_right, frame_left)

    # 4. Convertir a grises y calcular disparidad (siempre Izquierda primero)
    grayLeft = cv2.cvtColor(fixedLeft, cv2.COLOR_BGR2GRAY)
    grayRight = cv2.cvtColor(fixedRight, cv2.COLOR_BGR2GRAY)
    disparity = stereo.compute(grayLeft, grayRight)

    # 5. Escalar a 0-255 y aplicar mapa de color para visualizar
    disp_vis = cv2.normalize(disparity, None, 0, 255, cv2.NORM_MINMAX, dtype=cv2.CV_8U)
    disp_color = cv2.applyColorMap(disp_vis, cv2.COLORMAP_JET)

    cv2.imshow("Rectificadas (Izq | Der)", np.hstack((fixedLeft, fixedRight)))
    cv2.imshow("Mapa de Disparidad", disp_color)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap_right.release()
cap_left.release()
cv2.destroyAllWindows()