for (nombre, _), p in GetSources().items():
    if p.GetXMLName() == 'Glyph':
        for v in vistas:
            Hide(p, v)
for v in vistas:
    Render(v)
carpeta = os.path.join(os.path.dirname(BASE), 'videos_paraview')
escena.AnimationTime = escena.StartTime
SaveAnimation(os.path.join(carpeta, 'reologias_sin_flechas.mp4'), layout, ImageResolution=[1800, 640], FrameRate=10)
escena.AnimationTime = escena.EndTime
SaveScreenshot(os.path.join(carpeta, 'reologias_estacionario_sin_flechas.png'), layout, ImageResolution=[1800, 640])
print('sin flechas listo')
