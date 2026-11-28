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
SaveScreenshot(os.path.join(carpeta, 'reologias_estacionario.png'), layout, ImageResolution=[1800, 640])
escena.AnimationTime = escena.StartTime
SaveAnimation(os.path.join(carpeta, 'reologias_velocidad.mp4'), layout, ImageResolution=[1800, 640], FrameRate=10)
print('video listo 2')
