CARACTER_CHOICES = [
    ('Institución tecnológica', 'Institución Tecnológica'),
    ('Institución técnica profesional', 'Institución Técnica Profesional'),
    ('Institución universitaria/Escuela Tecnológica', 'Institución Universitaria / Escuela Tecnológica'),
    ('Universidad', 'Universidad'),
]

ORIGEN_CHOICES = [
    ('No oficial', 'No Oficial (Privado)'),
    ('Oficial', 'Oficial (Público)'),
]

DEPARTAMENTOS = [
    'antioquia', 'arauca', 'archipielago de san andres y providencia',
    'atlantico', 'bogota d c', 'bolivar', 'boyaca', 'caldas', 'caqueta',
    'casanare', 'cauca', 'cesar', 'choco', 'cordoba', 'cundinamarca',
    'huila', 'la guajira', 'magdalena', 'meta', 'narino',
    'norte de santander', 'putumayo', 'quindio', 'risaralda', 'santander',
    'sucre', 'tolima', 'valle del cauca',
]

MUNICIPIOS = [
    'aguachica', 'andes', 'apartado', 'arauca', 'armenia', 'barrancabermeja',
    'barranquilla', 'bello', 'bogota dc', 'bucaramanga', 'buenaventura',
    'caldas', 'cali', 'cartagena de indias', 'cartago', 'caucasia', 'chia',
    'chiquinquira', 'cienaga', 'covenas', 'cucuta', 'duitama',
    'el carmen de viboral', 'envigado', 'espinal', 'facatativa', 'florencia',
    'fusagasuga', 'girardot', 'guadalajara de buga', 'ibague', 'manizales',
    'marinilla', 'medellin', 'mocoa', 'monteria', 'neiva', 'nilo', 'ocana',
    'palmira', 'pamplona', 'pasto', 'pensilvania', 'pereira', 'popayan',
    'puerto colombia', 'quibdo', 'rionegro', 'rivera', 'roldanillo',
    'sabaneta', 'san andres', 'san gil', 'san juan del cesar',
    'santa fe de antioquia', 'santa marta', 'santa rosa de cabal',
    'sincelejo', 'socorro', 'sogamoso', 'tulua', 'tunja', 'turbo',
    'valledupar', 'villa de san diego de ubate', 'villavicencio', 'yopal',
]

DEPARTAMENTO_CHOICES = [(d, d.title()) for d in DEPARTAMENTOS]
MUNICIPIO_CHOICES = [(m, m.title()) for m in MUNICIPIOS]

SEMESTRE_CHOICES = [
    (1, 'Semestre 1 (enero – junio)'),
    (2, 'Semestre 2 (julio – diciembre)'),
]

# Umbrales de riesgo de deserción (tasa predicha, en %). Punto único de verdad
# (antes estaban hardcodeados en models.py, views.py y la plantilla).
# Operativos provisionales; validar contra percentiles del histórico (ver PR-9).
RIESGO_UMBRAL_MEDIO = 10.0   # tasa < 10%        -> bajo
RIESGO_UMBRAL_ALTO = 20.0    # 10% <= tasa < 20% -> medio ; tasa >= 20% -> alto

# Matricula minima para considerar la tasa de una IES estadisticamente confiable.
# El error estandar de una proporcion es sqrt(p(1-p)/N): para N=24 ~10pp, N>=100 ~5pp.
# Por debajo de este umbral la tasa es ruido (muestra pequena) y no encabeza el TOP,
# pero la IES sigue VISIBLE y marcada (no se oculta). Ver DQ-TARGET / PR-11.
MIN_MATRICULADOS_CONFIABLE = 100

# Costo de referencia por estudiante-año (COP) para traducir los "estudiantes
# retenibles" a "recursos publicos en riesgo". Supuesto declarado y conservador,
# del orden del costo anual de un cupo de educacion superior subsidiada en Colombia.
# Configurable; sirve para priorizar inversion, no es una cifra contable exacta.
VALOR_ESTUDIANTE_COP = 3_000_000
