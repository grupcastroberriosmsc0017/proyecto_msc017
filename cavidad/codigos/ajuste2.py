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
SaveScreenshot(os.path.join(carpeta, 'reologias_estacionario.png'), layout, ImageResolution=[1800, 640])
print('png listo 2')
