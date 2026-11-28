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
SaveScreenshot(os.path.join(carpeta, 'reologias_estacionario.png'), layout, ImageResolution=[1800, 640])
print('png listo')
