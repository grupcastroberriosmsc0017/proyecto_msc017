# Cavidad cuadrada: las tres reologías lado a lado en ParaView
# Uso: ParaView > View > Python Shell > Run Script > elegir este archivo.
# Requiere ParaView 5.9 o más nuevo.

import os
from paraview.simple import *

# ---------------- opciones que puedes cambiar ----------------
CAMPO = 'velocidad'          # 'velocidad', 'viscosidad_relativa', 'vorticidad', 'presion' o 'corriente'
FLECHAS = False              # flechas blancas encima (solo tiene sentido con 'velocidad')
GUARDAR_VIDEO = False        # True = además guarda el video .avi en la carpeta videos_paraview
CUADROS_POR_SEGUNDO = 10
# -------------------------------------------------------------

# carpeta de los resultados (la del script, o la ruta del PC)
candidatas = []
try:
    candidatas.append(os.path.dirname(os.path.abspath(__file__)))
except NameError:
    pass
candidatas += [r'C:\Users\Admin\ProyectoCFD\cavidad\resultados\simulacion',
               os.path.expanduser('~/ProyectoCFD/cavidad/resultados/simulacion')]
BASE = next((c for c in candidatas
             if os.path.isfile(os.path.join(c, 'newtoniano', 'paraview_tiempo.xdmf'))), None)
if BASE is None:
    raise RuntimeError('No encuentro las carpetas newtoniano/carreau/cross. '
                       'Pon este script dentro de resultados\\simulacion.')

CASOS = [('newtoniano', 'Newtoniano'), ('carreau', 'Carreau'), ('cross', 'Cross')]


def leer(carpeta):
    """Lee el xdmf de FEniCSx y se queda solo con el campo pedido."""
    archivo = os.path.join(BASE, carpeta, 'paraview_tiempo.xdmf')
    r = Xdmf3ReaderS(registrationName=carpeta, FileName=[archivo])
    try:
        r.GridStatus = [CAMPO]            # cada campo viene como una malla aparte
    except Exception:
        pass
    try:
        r.PointArrayStatus = [CAMPO]
    except Exception:
        pass
    r.UpdatePipeline()
    # el lector entrega varias piezas y solo una trae el campo: nos quedamos con esa
    pf = ProgrammableFilter(registrationName=carpeta + '_' + CAMPO, Input=r)
    pf.OutputDataSetType = 'vtkUnstructuredGrid'
    pf.Script = (
        "inp = self.GetInputDataObject(0, 0)\n"
        "out = self.GetOutputDataObject(0)\n"
        "if inp.IsA('vtkDataSet'):\n"
        "    out.ShallowCopy(inp)\n"
        "else:\n"
        "    it = inp.NewIterator()\n"
        "    it.InitTraversal()\n"
        "    while not it.IsDoneWithTraversal():\n"
        "        d = it.GetCurrentDataObject()\n"
        "        if d is not None and d.GetPointData().GetArray('%s') is not None:\n"
        "            out.ShallowCopy(d)\n"
        "            break\n"
        "        it.GoToNextItem()\n" % CAMPO)
    pf.UpdatePipeline()
    return pf


def poner_texto(vista, texto, lugar):
    t = Text(Text=texto)
    d = Show(t, vista)
    d.FontSize = 22
    for nombre in (lugar, lugar.replace(' ', '')):   # el nombre cambia según versión
        try:
            d.WindowLocation = nombre
            break
        except Exception:
            pass


# layout con tres vistas en fila
layout = CreateLayout('Tres reologias')
vistas = [CreateView('RenderView') for _ in CASOS]
AssignViewToLayout(view=vistas[0], layout=layout, hint=0)
layout.SplitHorizontal(0, 1.0 / 3.0)
layout.SplitHorizontal(2, 0.5)
AssignViewToLayout(view=vistas[1], layout=layout, hint=5)
AssignViewToLayout(view=vistas[2], layout=layout, hint=6)

fuentes = []
for (carpeta, titulo), v in zip(CASOS, vistas):
    src = leer(carpeta)
    fuentes.append(src)
    d = Show(src, v)
    if CAMPO == 'velocidad':
        ColorBy(d, ('POINTS', 'velocidad', 'Magnitude'))
    else:
        ColorBy(d, ('POINTS', CAMPO))
    d.SetScalarBarVisibility(v, False)

    if FLECHAS and CAMPO == 'velocidad':
        g = Glyph(Input=src, GlyphType='Arrow')
        g.OrientationArray = ['POINTS', 'velocidad']
        g.ScaleArray = ['POINTS', 'No scale array']
        g.ScaleFactor = 0.035
        try:
            g.GlyphMode = 'Uniform Spatial Distribution (Surface Sampling)'
            g.MaximumNumberOfSamplePoints = 250
        except Exception:
            try:
                g.GlyphMode = 'Every Nth Point'
                g.Stride = 25
            except Exception:
                pass
        dg = Show(g, v)
        ColorBy(dg, None)
        dg.AmbientColor = [1, 1, 1]
        dg.DiffuseColor = [1, 1, 1]

    # vista 2D centrada en el cuadrado [0,1]x[0,1]
    v.InteractionMode = '2D'
    v.OrientationAxesVisibility = 0
    v.CameraPosition = [0.5, 0.5, 3.0]
    v.CameraFocalPoint = [0.5, 0.5, 0.0]
    v.CameraViewUp = [0.0, 1.0, 0.0]
    v.CameraParallelScale = 0.56
    poner_texto(v, titulo, 'Upper Center')

# las tres cámaras se mueven juntas
AddCameraLink(vistas[0], vistas[1], 'cam01')
AddCameraLink(vistas[0], vistas[2], 'cam02')

# tiempo: usar los pasos guardados (0.5 a 40)
escena = GetAnimationScene()
escena.UpdateAnimationUsingDataTimeSteps()
escena.AnimationTime = escena.EndTime

# reloj en la primera vista
tiempo = AnnotateTime()
try:
    from paraview import compatibility
    nuevo = compatibility.GetVersion() >= (5, 10)
except Exception:
    nuevo = True
tiempo.Format = 't = {time:.1f}' if nuevo else 't = %.1f'
dt = Show(tiempo, vistas[0])
dt.FontSize = 18
try:
    dt.WindowLocation = 'Lower Left Corner'
except Exception:
    dt.WindowLocation = 'LowerLeftCorner'

# misma escala de colores en las tres vistas
lut = GetColorTransferFunction(CAMPO)
if CAMPO == 'velocidad':
    lut.VectorMode = 'Magnitude'
    lo, hi = 0.0, 1.0                      # la tapa va a 1
else:
    lo, hi = None, None
    for src in fuentes:
        src.UpdatePipeline(escena.EndTime)
        a, b = src.PointData[CAMPO].GetRange()
        lo = a if lo is None else min(lo, a)
        hi = b if hi is None else max(hi, b)
lut.RescaleTransferFunction(lo, hi)
try:
    lut.AutomaticRescaleRangeMode = 'Never'
except Exception:
    pass
GetOpacityTransferFunction(CAMPO).RescaleTransferFunction(lo, hi)

barra = GetScalarBar(lut, vistas[2])
barra.Title = {'velocidad': '|u|', 'viscosidad_relativa': 'mu / mu_N'}.get(CAMPO, CAMPO)
barra.ComponentTitle = ''
barra.Visibility = 1

SetActiveView(vistas[0])
escena.AnimationTime = escena.StartTime
Render(vistas[0]); Render(vistas[1]); Render(vistas[2])

if GUARDAR_VIDEO:
    salida = os.path.join(os.path.dirname(BASE), 'videos_paraview')
    os.makedirs(salida, exist_ok=True)
    nombre = os.path.join(salida, 'reologias_%s.mp4' % CAMPO)
    SaveAnimation(nombre, layout, ImageResolution=[1800, 640],
                  FrameRate=CUADROS_POR_SEGUNDO)
    print('Video guardado en', nombre)
# Ajustes de tamaño de letra, barra de colores y flechas, y re-grabación
for v in vistas:
    v.CameraParallelScale = 0.60
    v.CameraFocalPoint = [0.5, 0.47, 0.0]
    v.CameraPosition = [0.5, 0.47, 3.0]
for p in GetSources().values():
    if p.GetXMLName() == 'TextSource':
        for v in vistas:
            r = GetDisplayProperties(p, v)
            if r is not None and r.Visibility:
                r.FontSize = 7
    if p.GetXMLName() == 'AnnotateTime':
        r = GetDisplayProperties(p, vistas[0])
        r.FontSize = 5
        r.WindowLocation = 'Lower Right Corner'
    if p.GetXMLName() == 'Glyph':
        p.ScaleFactor = 0.05
        try:
            p.MaximumNumberOfSamplePoints = 180
        except Exception:
            pass
barra.TitleFontSize = 6
barra.LabelFontSize = 5
barra.ScalarBarLength = 0.45
barra.ScalarBarThickness = 8
barra.RangeLabelFormat = '%-#.1f'
barra.WindowLocation = 'Any Location'
barra.Position = [0.90, 0.08]
barra.Title = '|u|'
escena.AnimationTime = escena.EndTime
for v in vistas:
    Render(v)
carpeta = os.path.join(os.path.dirname(BASE), 'videos_paraview')
SaveScreenshot(os.path.join(carpeta, 'reologias_estacionario_sin_flechas.png'), layout, ImageResolution=[1800, 640])
print('png listo')
titulos = {'Newtoniano': 0, 'Carreau': 1, 'Cross': 2}
for (nombre, _), p in GetSources().items():
    if p.GetXMLName() == 'TextSource' and p.Text in titulos:
        for i, v in enumerate(vistas):
            if i == titulos[p.Text]:
                r = Show(p, v); r.FontSize = 7; r.WindowLocation = 'Upper Center'
            else:
                Hide(p, v)
    if nombre.startswith('AnnotateTime'):
        for i, v in enumerate(vistas):
            if i == 0:
                r = Show(p, v); r.FontSize = 5; r.WindowLocation = 'Lower Left Corner'
            else:
                Hide(p, v)
barra.RangeLabelFormat = '{:<#.1f}'
for v in vistas:
    Render(v)
carpeta = os.path.join(os.path.dirname(BASE), 'videos_paraview')
SaveScreenshot(os.path.join(carpeta, 'reologias_estacionario_sin_flechas.png'), layout, ImageResolution=[1800, 640])
print('png listo 2')
barra.AutomaticLabelFormat = 0
barra.LabelFormat = '{:.1f}'
barra.RangeLabelFormat = '{:.1f}'
barra.AddRangeLabels = 1
barra.DrawTickLabels = 1
barra.Position = [0.935, 0.12]
barra.ScalarBarLength = 0.5
barra.LabelColor = [1, 1, 1]
for v in vistas:
    Render(v)
carpeta = os.path.join(os.path.dirname(BASE), 'videos_paraview')
SaveScreenshot(os.path.join(carpeta, 'reologias_estacionario_sin_flechas.png'), layout, ImageResolution=[1800, 640])
escena.AnimationTime = escena.StartTime
SaveAnimation(os.path.join(carpeta, 'reologias_sin_flechas.mp4'), layout, ImageResolution=[1800, 640], FrameRate=10)
print('sin flechas listo')
