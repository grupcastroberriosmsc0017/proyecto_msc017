"""Datos para las vistas interactivas de VK16."""
import base64
import json
from pathlib import Path

import numpy as np
import pandas as pd
from vk16_view import display_view

LABELS={"c_L":"Sustentación Cᴸ [-]","c_D":"Arrastre Cᴅ [-]",
        "dp":"Diferencia de presión Δp [Pa]","energia":"Energía archivada",
        "n_celdas":"Número de celdas","Re(t)":"Reynolds impuesto [-]"}

def case_root(path):
    directory=Path(path).resolve()
    return next(q for q in (directory,*directory.parents) if (q/'casos').is_dir())

def records(root, n):
    folder=next((root/'casos').glob(f'{n:02d}_*'))
    data=folder/'datos'
    return folder, pd.read_csv(next(data.glob('serie_*.csv'))), json.loads(next(data.glob('resultados_*.json')).read_bytes())

def roots(frame):
    x,y=(frame[k].to_numpy() for k in ('t','c_L'))
    i=np.flatnonzero((y[:-1]<=0)&(y[1:]>0))
    return x[i]-y[i]*(x[i+1]-x[i])/(y[i+1]-y[i])

def trace(label,x,y):
    a,b=np.asarray(x,dtype=float),np.asarray(y,dtype=float)
    finite=np.isfinite(x)&np.isfinite(y)
    order=np.argsort(a[finite],kind='stable')
    return {"name":label,"x":np.round(a[finite][order],8).tolist(),
            "y":np.round(b[finite][order],9).tolist()}

def lines(title, subtitle, xlabel, groups, detail=None):
    out=dict(type='lines',title=title,subtitle=subtitle,xlabel=xlabel,groups=groups)
    if detail: out['detail']=list(map(float,detail))
    return out

def case_series(root, csv, tag, detail=None, ext_window=False):
    root=Path(root)
    a=pd.read_csv(root/csv)
    if ext_window:
        _,ext,_=records(root,4)
        a=pd.concat([a,ext[(ext.t>8)&(ext.t<=12)]],ignore_index=True)
    columns=['c_L','c_D','dp','energia','n_celdas','Re(t)']
    if tag=='D9-RAMP':
        t=a.t.to_numpy()
        a['Re(t)']=np.where(t<8,50*(1-np.cos(np.pi*t/8)),
                            np.where(t<=20,100,50*(1+np.cos(np.pi*(t-20)/8))))
    available=[k for k in columns if k in a]
    groups=[dict(name=LABELS[k],traces=[trace(tag,a.t,a[k])]) for k in available]
    return lines('Evolución temporal del caso',
                 'Elige una variable y el intervalo de lectura.', 'Tiempo [s]',groups,detail)

def benchmark(root):
    _,ext,r=records(root,4)
    frame=ext[(ext.t>8)&(ext.t<=12)].copy()
    px=frame.t.to_numpy(); ly=frame.c_L.to_numpy()
    i=np.flatnonzero((ly[1:-1]>ly[:-2])&(ly[1:-1]>=ly[2:])&(ly[1:-1]>0))+1
    per=np.mean(np.diff(roots(frame)))
    eligible=i[px[i]+per/2<=px[-1]]
    peak=px[eligible[-1]]
    at=peak+per/2
    pressure=frame.dp.to_numpy()
    sampled_dp=np.interp(px[eligible]+per/2,px,pressure)
    # Cuadrática de tres puntos sobre la malla temporal uniforme de EXT.
    left, center, right=ly[eligible-1], ly[eligible], ly[eligible+1]
    step=px[eligible+1]-px[eligible]
    refined_peak=px[eligible]+0.5*step*(left-right)/(left-2*center+right)
    refined_dp=np.interp(refined_peak+per/2,px,pressure)
    phase_check=dict(
        sampled_first_pa=float(sampled_dp[0]), sampled_last_pa=float(sampled_dp[-1]),
        quadratic_first_pa=float(refined_dp[0]), quadratic_last_pa=float(refined_dp[-1]),
    )
    return dict(St=.1/per, pressure_phase_check=phase_check, c_D_max=float(frame.c_D.max()), c_L_max=float(frame.c_L.max()),
                c_L_min=float(frame.c_L.min()), period=float(per),t_peak=float(peak),
                t_dp=float(at),dp=float(sampled_dp[-1]),dp_mean=float(frame.dp.mean()))

def dfloat(value):
    return float(value)

def convergence(root, axis):
    ids=[5,6,3] if axis=='space' else [8,7,3]
    hkey='h_cil' if axis=='space' else 'dt'
    rec=[records(root,n)[2] for n in ids]
    xs=[d[hkey]*1000 for d in rec]
    keys={'St':('Strouhal [-]',DFG_BANDS['St']),'c_D_max':('Arrastre máximo [-]',DFG_BANDS['c_D_max']),
          'c_L_max':('Máximo |Cᴸ| archivado [-]',None)}
    groups=[]
    for k,(label,band) in keys.items():
        x=dict(name=label,traces=[trace('Campaña ACE',xs,[d[k] for d in rec])])
        if band:x['band']=band
        groups.append(x)
    return lines('Refinamiento espacial' if axis=='space' else 'Refinamiento temporal',
        'Elige la magnitud para ver su sensibilidad a la discretización.',
        'Tamaño cerca del cilindro [mm]' if axis=='space' else 'Paso de tiempo [ms]',groups)

def sensitivity(root):
    groups=[]
    runs=[('Velocidad media [m/s]',range(10,15),'umean',1),
          ('Viscosidad dinámica [mPa·s]',[16,12,15],'mu',1000),
          ('Densidad [kg/m³]',[17,12,18],'rho',1)]
    for label,ids,key,scale in runs:
        data=[records(root,n)[2] for n in ids]
        groups.append(dict(name=label,traces=[trace('St según '+label,[q[key]*scale for q in data],[q['St'] for q in data])]))
    data=[[records(root,n)[2] for n in i] for i in [range(10,15),[15,12,16],[17,12,18],[20]]]
    plotted=[trace(name,[r['Re'] for r in g],[r['St'] for r in g]) for name,g in zip(['Velocidad','Viscosidad','Densidad','Auditoría fina'],data)]
    re=lines('Comparación de las tres rutas en función de Re','A Re=40 no se asigna St.', 'Re [-]',[dict(name='St [-]',traces=plotted)])
    by_input=[]
    for group in groups:
        by_input.append(lines('Strouhal al variar '+group['name'].split(' [')[0].lower(),
            'La ordenada corresponde a St [-].',group['name'],[dict(name='St [-]',traces=group['traces'])]))
    return [re,*by_input]

def rheo_series(root):
    cases=[]
    for n,label in [(21,'Newton'),(22,'Carreau'),(23,'Cross')]:
        _,frame,_=records(root,n)
        a,b=roots(frame)[-2:]
        q=frame[(frame.t>=a)&(frame.t<=b)]
        cases.append((label,(q.t-a)/(b-a),q))
    groups=[dict(name=LABELS[k],traces=[trace(name,t,q[k]) for name,t,q in cases])
            for k in ('c_L','c_D','dp')]
    return lines('Un ciclo por modelo', 'Fase 0 en el cruce ascendente de Cᴸ. Fuerzas según el posproceso archivado.',
                 'Fracción de período [-]',groups)

def ramp(root):
    _,f,_=records(root,25)
    t=f.t.to_numpy()
    w=250
    starts=np.arange(0,len(t)-w+1,w)
    center=(t[starts]+t[starts+w-1])/2
    c=f.c_L.to_numpy()
    e=np.array([abs(c[i:i+w]).max() for i in starts])
    re=np.where(t<8,50*(1-np.cos(np.pi*t/8)),np.where(t<=20,100,50*(1+np.cos(np.pi*(t-20)/8))))
    return lines('Rampa D.9', 'Los centros de ventana provienen de los tiempos físicos del CSV.',
        'Tiempo [s]',[dict(name='Envolvente |Cᴸ| [-]',traces=[trace('Envolvente',center,e),trace('Umbral 5 %',center,np.full(len(e),.05*e.max()))]),
                     dict(name='Reynolds impuesto [-]',traces=[trace('Re(t)',t,re)])])

def sample(path, reference_pressure=False):
    from matplotlib.tri import Triangulation, LinearTriInterpolator
    from vtk import vtkXMLUnstructuredGridReader
    from vtk.util.numpy_support import vtk_to_numpy

    reader=vtkXMLUnstructuredGridReader()
    reader.SetFileName(str(path))
    reader.Update()
    mesh=reader.GetOutput()
    x=vtk_to_numpy(mesh.GetPoints().GetData())
    conn=vtk_to_numpy(mesh.GetCells().GetConnectivityArray()).reshape(-1,3)
    field=mesh.GetPointData()
    vel=vtk_to_numpy(field.GetArray('u'))
    w=vtk_to_numpy(field.GetArray('omega')).ravel()
    p=vtk_to_numpy(field.GetArray('p')).ravel().copy()
    if reference_pressure:
        j=np.flatnonzero(np.isclose(x[:,0],2.2,atol=1e-8))
        j=j[np.argsort(x[j,1])]
        p-=np.trapezoid(p[j],x[j,1])/(x[j[-1],1]-x[j[0],1])
    tri=Triangulation(x[:,0],x[:,1],conn)
    nx,ny=352,68
    xs=(np.arange(nx)+.5)*2.2/nx
    ys=.41-(np.arange(ny)+.5)*.41/ny
    xx,yy=np.meshgrid(xs,ys)
    data={'omega':(w,.05),'speed':(np.hypot(vel[:,0],vel[:,1]),.001),
          'ux':(vel[:,0],.001),'pressure':(p,.001)}
    maps={}
    for k,(z,step) in data.items():
        u=LinearTriInterpolator(tri,z)(xx,yy)
        values=np.rint(u.filled(0)/step).astype('<i2')
        values[np.ma.getmaskarray(u)]=-32768
        maps[k]=base64.b64encode(values.tobytes()).decode('ascii')
    physical_time=vtk_to_numpy(mesh.GetFieldData().GetArray('TimeValue'))[0]
    return dict(time=float(physical_time),maps=maps)

def field_maps(root, selection='rheo'):
    opt={'rheo':('Newton, Carreau y Cross','Cuatro fases de un ciclo de desprendimiento. Escala común por variable.'),
         'ACE':('Estela de von Kármán · ACE','Velocidad, presión y vorticidad exportadas a t = 12 s.')}
    title,sub=opt.get(selection,(selection,'Campos comparables con la escala común de las tres reologías.'))
    names=['Newton','Carreau','Cross'] if selection=='rheo' else [selection]
    keys={'Newton':21,'Carreau':22,'Cross':23,'ACE':3}
    cases=[]
    for name in names:
        case=next((root/'casos').glob(f'{keys[name]:02d}_*'))
        paths=[case/'datos/ACE_t12s.vtu'] if name=='ACE' else sorted((case/'datos').glob('Campo_fase_*.vtu'))
        frames=[sample(p,reference_pressure=name!='ACE') for p in paths]
        assert len(frames)==(1 if name=='ACE' else 4)
        cases.append(dict(name=name,frames=frames))
    var=[dict(key='omega',name='Vorticidad ω [s⁻¹]',step=.05,range=[-32,32],full=[-460,460] if selection=='ACE' else [-660,660],kind='divergent'),
         dict(key='speed',name='Magnitud de velocidad |u| [m/s]',step=.001,range=[0,2.5],kind='sequential'),
         dict(key='ux',name='Velocidad longitudinal uₓ [m/s]',step=.001,range=[-2.5,2.5],kind='divergent'),
         dict(key='pressure',name=('Presión p [Pa]' if selection=='ACE' else 'Presión relativa a la salida [Pa]'),
              step=.001,range=[-2.5,2.5],kind='divergent')]
    return dict(type='fields',title=title,subtitle=sub,cases=cases,variables=var,nx=352,ny=68,xr=[0,2.2],yr=[0,.41],
                phases=['Instantánea'] if selection=='ACE' else ['0 % · cruce ascendente','25 %','50 %','75 %'])

def mesh_maps(root, csv=None):
    from vtk import vtkXMLUnstructuredGridReader
    from vtk.util.numpy_support import vtk_to_numpy

    root=Path(root)
    if csv is not None:
        sets=[(Path(csv).stem,root/csv)]
    else:
        folders=[(1,"Piloto"),(5,"Gruesa"),(2,"Base"),(6,"Intermedia"),(3,"ACE"),(20,"Auditoría Re=150")]
        sets=[(name, next((root/'casos').glob(f"{i:02d}_*"))/'malla.vtu') for i,name in folders]
        r4=next((root/'casos').glob('26*R4'))
        sets += [("R4 inicial",r4/'malla_inicial.vtu'),("R4 final",r4/'malla_final.vtu')]
    entries=[]
    for name,path in sets:
        reader=vtkXMLUnstructuredGridReader()
        reader.SetFileName(str(path))
        reader.Update()
        mesh=reader.GetOutput()
        pts=np.asarray(vtk_to_numpy(mesh.GetPoints().GetData()),dtype=float)[:,:2]
        offsets=vtk_to_numpy(mesh.GetCells().GetOffsetsArray())
        topology=vtk_to_numpy(mesh.GetCells().GetConnectivityArray())
        edges=set()
        for i,j in zip(offsets[:-1],offsets[1:]):
            cell=topology[i:j]
            edges.update(tuple(sorted((int(a),int(b)))) for a,b in zip(cell,np.roll(cell,-1)))
        entries.append(dict(name=name,xy=np.round(pts,7).tolist(),e=sorted(edges),cells=mesh.GetNumberOfCells(),
            bounds=[float(pts[:,0].min()),float(pts[:,0].max()),float(pts[:,1].min()),float(pts[:,1].max())]))
    return dict(type='mesh',title='Malla del dominio',subtitle='El selector muestra el canal completo o las aristas en el perímetro del cilindro.',meshes=entries)


DFG_BANDS = {
    'St': (0.295, 0.305),
    'c_D_max': (3.22, 3.24),
    'c_L_max': (0.99, 1.01),
    'dp': (2.46, 2.50),
}
MOTOR_LIFT_BAND = (0.98, 1.02)
SCHAEFER_TUREK = 'https://kent-and.github.io/mek4250/2021/SchaeferTurek1996.pdf#page=13'


def decimal(value, digits=6, trim=False):
    """Formato de lectura. Los valores de los archivos fuente se preservan."""
    if value is None or not np.isfinite(value):
        return '—'
    result = f'{value:.{digits}f}'
    if trim and '.' in result:
        result = result.rstrip('0').rstrip('.')
    return result.replace('.', ',')


def benchmark_rows(root, values=None):
    if values is None:
        values = benchmark(root)
    labels = [
        ('St', 'Strouhal'),
        ('c_D_max', 'Arrastre máximo'),
        ('c_L_max', 'Sustentación máxima con signo'),
        ('dp', 'Δp a medio período desde el máximo positivo [Pa]'),
    ]
    rows = []
    for key, label in labels:
        low, high = DFG_BANDS[key]
        value = values[key]
        precision = 3 if key == 'St' else 2
        band = f'{decimal(low, precision)} a {decimal(high, precision)}'
        if value < low:
            status = f'{decimal((1 - value / low) * 100, 2)} % bajo el límite inferior'
        elif value > high:
            status = f'{decimal((value / high - 1) * 100, 2)} % sobre el límite superior'
        else:
            status = 'Dentro'
        rows.append((label, decimal(value), band, status))
    return rows


def rheology_rows(root):
    probe = json.loads((root / 'postproceso/strouhal_sonda.json').read_bytes())
    values = []
    base = records(root, 21)[2]['St']
    for number, label in [(21, 'Newton'), (22, 'Carreau'), (23, 'Cross')]:
        _, _, archived = records(root, number)
        measured = next(row['St'] for key, row in probe.items() if key.startswith(f'{number}_'))
        values.append((label, archived['St'], measured,
                       (archived['St'] / base - 1) * 100,
                       archived['c_D_max'], archived['c_L_max']))
    return values


def paraview_series(folder):
    """Encuentra colecciones con referencias a archivos locales existentes."""
    import xml.etree.ElementTree as ET

    for path in (*sorted(folder.rglob('*.xdmf')), *sorted(folder.rglob('*.pvd'))):
        try:
            xml = ET.parse(path)
        except ET.ParseError:
            continue
        if path.suffix == '.xdmf':
            if not any(e.get('CollectionType') == 'Temporal' for e in xml.iter('Grid')):
                continue
            refs = {
                e.text.strip().split(':', 1)[0]
                for e in xml.iter('DataItem')
                if e.get('Format', '').upper() == 'HDF' and e.text
            }
        else:
            refs = {e.get('file') for e in xml.iter('DataSet') if e.get('file')}
        if refs and all((path.parent / ref).is_file() and
                        (path.parent / ref).stat().st_size > 0 for ref in refs):
            yield path


def matrix_groups(root):
    catalog = json.loads((Path(__file__).parent / 'vk16_catalogo.json').read_bytes())
    for group in catalog:
        for row in group['casos']:
            files = [root / name for name in row['archivos']]
            folder = root.joinpath(*Path(row['archivos'][0]).parts[:2])
            if not all(path.exists() for path in files):
                raise FileNotFoundError(next(path for path in files if not path.exists()))
            row['series'] = [str(path.relative_to(root).as_posix())
                             for path in paraview_series(folder)]
            row['data'] = next((json.loads(path.read_bytes()) for path in files
                                if path.suffix == '.json'), {})
            if row['tag'] in ('VER-D5', 'SYM-FULL', 'SYM-HALF'):
                frame = pd.read_csv(next(path for path in files if path.suffix == '.csv'))
                start, end = (9, 10) if row['tag'] == 'VER-D5' else (40, 50)
                row['steady_drag'] = frame.loc[frame.t.between(start, end), 'c_D'].mean()
                row['steady_window'] = f'{start}–{end} s'
    return catalog
