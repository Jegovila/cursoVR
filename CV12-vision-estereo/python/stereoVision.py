import time
import cv2
import numpy as np
import mediapipe as mp
import calibration

mp_facedetector = mp.solutions.face_detection
mp_draw = mp.solutions.drawing_utils

# 1. Abrir cámaras (mismo orden físico que en calibration.py)
cap_right = cv2.VideoCapture(3, cv2.CAP_DSHOW)
cap_left = cv2.VideoCapture(1, cv2.CAP_DSHOW)

for cap in (cap_right, cap_left):
    cap.set(cv2.CAP_PROP_AUTOFOCUS, 2)
    cap.set(28, 0)

def obtener_centro_rostro(results, ancho, alto):
    """Devuelve (cx, cy) en píxeles del primer rostro detectado, o None."""
    if not results.detections:
        return None
    bBox = results.detections[0].location_data.relative_bounding_box
    cx = (bBox.xmin + bBox.width / 2.0) * ancho
    cy = (bBox.ymin + bBox.height / 2.0) * alto
    return (cx, cy)

with mp_facedetector.FaceDetection(min_detection_confidence=0.7) as face_detection:
    while cap_right.isOpened() and cap_left.isOpened():
        succes_right, frame_right = cap_right.read()
        succes_left, frame_left = cap_left.read()

        if not succes_right or not succes_left:
            break

        start = time.time()

        # 2. Rectificar ambas imágenes con tu calibración guardada
        fixedRight, fixedLeft = calibration.undistortRectify(frame_right, frame_left)
        alto, ancho = fixedLeft.shape[:2]

        # 3. Detectar rostros sobre las imágenes YA rectificadas
        rgb_right = cv2.cvtColor(fixedRight, cv2.COLOR_BGR2RGB)
        rgb_left = cv2.cvtColor(fixedLeft, cv2.COLOR_BGR2RGB)

        results_right = face_detection.process(rgb_right)
        results_left = face_detection.process(rgb_left)

        if results_right.detections:
            for detection in results_right.detections:
                mp_draw.draw_detection(fixedRight, detection)

        if results_left.detections:
            for detection in results_left.detections:
                mp_draw.draw_detection(fixedLeft, detection)

        centro_right = obtener_centro_rostro(results_right, ancho, alto)
        centro_left = obtener_centro_rostro(results_left, ancho, alto)

        # 4. Triangular distancia métrica con la matriz Q
        if centro_right is None or centro_left is None:
            cv2.putText(fixedLeft, "TRACKING LOST", (30, 45),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)
            cv2.putText(fixedRight, "TRACKING LOST", (30, 45),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)
        else:
            xL, yL = centro_left
            xR, yR = centro_right
            disparidad = xL - xR  # En píxeles sobre imágenes rectificadas

            if disparidad > 0:
                punto_disp = np.array([[[xL, yL, disparidad]]], dtype=np.float32)
                X_mm, Y_mm, Z_mm = cv2.perspectiveTransform(punto_disp, calibration.Q)[0][0]
                Z_cm = Z_mm / 10.0

                texto = f"Z: {Z_cm:.1f} cm (d: {disparidad:.1f} px)"
                cv2.putText(fixedLeft, texto, (30, 45),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
                cv2.putText(fixedRight, f"Z: {Z_cm:.1f} cm", (30, 45),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)

                # Dibujar el centro usado para triangular
                cv2.circle(fixedLeft, (int(xL), int(yL)), 5, (0, 255, 0), -1)
                cv2.circle(fixedRight, (int(xR), int(yR)), 5, (0, 255, 0), -1)
            else:
                cv2.putText(fixedLeft, "Disparidad invalida (revisar orden L/R)", (20, 45),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 165, 255), 2)

        fps = 1.0 / max(time.time() - start, 1e-6)
        cv2.putText(fixedLeft, f"FPS: {int(fps)}", (20, alto - 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

        cv2.imshow("Rostro Estereo (Izq | Der)", np.hstack((fixedLeft, fixedRight)))

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

cap_right.release()
cap_left.release()
cv2.destroyAllWindows()