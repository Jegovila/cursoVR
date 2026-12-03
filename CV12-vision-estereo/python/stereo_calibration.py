import os
import glob
import numpy as np
import cv2 as cv

# Carpeta exacta donde está guardado este script
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

################ 1. DETECCIÓN DE ESQUINAS DEL TABLERO #############################

chessboardSize = (6, 5)
frameSize = (640, 480)
tamano_cuadro_mm = 27.0  # mm

criteria = (cv.TERM_CRITERIA_EPS + cv.TERM_CRITERIA_MAX_ITER, 30, 0.001)

# Puntos 3D en el mundo real
objp = np.zeros((chessboardSize[0] * chessboardSize[1], 3), np.float32)
objp[:, :2] = np.mgrid[0:chessboardSize[0], 0:chessboardSize[1]].T.reshape(-1, 2) * tamano_cuadro_mm

objpoints = []
imgpointsL = []
imgpointsR = []

# sorted() asegura que cada foto izquierda corresponda exactamente con su pareja derecha
imagesLeft = sorted(glob.glob(os.path.join(BASE_DIR, 'images/stereoLeft/', '*.png')))
imagesRight = sorted(glob.glob(os.path.join(BASE_DIR, 'images/stereoRight/', '*.png')))

if not imagesLeft or not imagesRight:
    raise FileNotFoundError(f"No se encontraron imágenes en {BASE_DIR}\\I o {BASE_DIR}\\D")

for imgLeft, imgRight in zip(imagesLeft, imagesRight):
    imgL = cv.imread(imgLeft)
    imgR = cv.imread(imgRight)
    grayL = cv.cvtColor(imgL, cv.COLOR_BGR2GRAY)
    grayR = cv.cvtColor(imgR, cv.COLOR_BGR2GRAY)

    retL, cornersL = cv.findChessboardCorners(grayL, chessboardSize, None)
    retR, cornersR = cv.findChessboardCorners(grayR, chessboardSize, None)

    if retL and retR:
        objpoints.append(objp)

        cornersL = cv.cornerSubPix(grayL, cornersL, (11, 11), (-1, -1), criteria)
        imgpointsL.append(cornersL)

        cornersR = cv.cornerSubPix(grayR, cornersR, (11, 11), (-1, -1), criteria)
        imgpointsR.append(cornersR)

        cv.drawChessboardCorners(imgL, chessboardSize, cornersL, retL)
        cv.imshow('img left', imgL)
        cv.drawChessboardCorners(imgR, chessboardSize, cornersR, retR)
        cv.imshow('img right', imgR)
        # cv.waitKey(50)

cv.destroyAllWindows()

################ 2. CALIBRACIÓN INDIVIDUAL DE CADA CÁMARA #########################

retL, cameraMatrixL, distL, rvecsL, tvecsL = cv.calibrateCamera(
    objpoints, imgpointsL, frameSize, None, None
)
retR, cameraMatrixR, distR, rvecsR, tvecsR = cv.calibrateCamera(
    objpoints, imgpointsR, frameSize, None, None
)

################ 3. CALIBRACIÓN ESTÉREO ###########################################

flags = cv.CALIB_FIX_INTRINSIC
criteria_stereo = (cv.TERM_CRITERIA_EPS + cv.TERM_CRITERIA_MAX_ITER, 30, 0.001)

retStereo, cameraMatrixL, distL, cameraMatrixR, distR, rot, trans, essentialMatrix, fundamentalMatrix = cv.stereoCalibrate(
    objpoints, imgpointsL, imgpointsR,
    cameraMatrixL, distL,
    cameraMatrixR, distR,
    frameSize, criteria=criteria_stereo, flags=flags
)

################ 4. RECTIFICACIÓN ESTÉREO #########################################

rectifyScale = 1

rectL, rectR, projMatrixL, projMatrixR, Q, roi_L, roi_R = cv.stereoRectify(
    cameraMatrixL, distL,
    cameraMatrixR, distR,
    frameSize, rot, trans,
    flags=cv.CALIB_ZERO_DISPARITY,
    alpha=rectifyScale,
    newImageSize=(0, 0)
)

stereoMapL = cv.initUndistortRectifyMap(
    cameraMatrixL, distL, rectL, projMatrixL, frameSize, cv.CV_16SC2
)
stereoMapR = cv.initUndistortRectifyMap(
    cameraMatrixR, distR, rectR, projMatrixR, frameSize, cv.CV_16SC2
)

################ 5. GUARDADO DE PARÁMETROS Y DIAGNÓSTICO ##########################

xml_path = os.path.join(BASE_DIR, 'stereoMap.xml')
cv_file = cv.FileStorage(xml_path, cv.FILE_STORAGE_WRITE)

cv_file.write('stereoMapL_x', stereoMapL[0])
cv_file.write('stereoMapL_y', stereoMapL[1])
cv_file.write('stereoMapR_x', stereoMapR[0])
cv_file.write('stereoMapR_y', stereoMapR[1])
cv_file.write('Q', Q)

cv_file.release()

print("Archivo guardado en:", xml_path)
print("Error RMS Izq:", retL)
print("Error RMS Der:", retR)
print("Error RMS Estéreo:", retStereo)
print("\nMatriz Q:\n", Q)

angles, _, _, _, _, _ = cv.RQDecomp3x3(rot)
print("\nTraslación T (X, Y, Z) [mm]:", trans.ravel())
print("Rotación (Pitch, Yaw, Roll) [grados]:", angles)