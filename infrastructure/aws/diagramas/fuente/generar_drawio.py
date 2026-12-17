"""Genera el .drawio de la arquitectura AWS final de EcoRAEE (todo en Fargate)."""
import sys
from xml.sax.saxutils import escape

out = sys.argv[1]
cells, n = [], [1]

def nid():
    n[0] += 1
    return f"c{n[0]}"

ICON = ("sketch=0;outlineConnect=0;fontColor=#232F3E;strokeColor=#ffffff;dashed=0;verticalLabelPosition=bottom;"
        "verticalAlign=top;align=center;html=1;fontSize=12;fontStyle=0;aspect=fixed;shape=mxgraph.aws4.resourceIcon;"
        "resIcon=mxgraph.aws4.{res};fillColor={color};")
SHAPE = ("sketch=0;outlineConnect=0;fontColor=#232F3E;dashed=0;verticalLabelPosition=bottom;verticalAlign=top;"
         "align=center;html=1;fontSize=12;aspect=fixed;shape=mxgraph.aws4.{res};fillColor={color};strokeColor=none;")
GROUP = ("sketch=0;shape=mxgraph.aws4.group;grIcon=mxgraph.aws4.{gr};strokeColor={stroke};fillColor={fill};"
         "verticalAlign=top;align=left;spacingLeft=30;fontColor={font};dashed=0;html=1;fontSize=13;fontStyle=1;container=0;")
BOX = ("rounded=0;whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};dashed={dashed};verticalAlign=top;"
       "align=left;spacingLeft=10;spacingTop=4;fontColor={font};fontSize=13;fontStyle=1;")
TEXT = "text;html=1;align=left;verticalAlign=top;whiteSpace=wrap;fontSize=11;fontColor=#232F3E;"

def vertex(value, style, x, y, w, h):
    i = nid()
    cells.append(f'<mxCell id="{i}" value="{escape(value, {chr(34): "&quot;"})}" style="{style}" vertex="1" parent="1">'
                 f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
    return i

def icon(value, res, color, x, y, size=64):
    return vertex(value, ICON.format(res=res, color=color), x, y, size, size)

def shape(value, res, color, x, y, w=64, h=64):
    return vertex(value, SHAPE.format(res=res, color=color), x, y, w, h)

def edge(src, dst, label="", pts=(), dashed=False, color="#232F3E", extra=""):
    i = nid()
    style = (f"edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;endArrow=block;endFill=1;strokeWidth=2;fontSize=11;"
             f"strokeColor={color};fontColor={color};labelBackgroundColor=#ffffff;dashed={1 if dashed else 0};{extra}")
    points = "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in pts)
    arr = f'<Array as="points">{points}</Array>' if pts else ""
    cells.append(f'<mxCell id="{i}" value="{escape(label)}" style="{style}" edge="1" parent="1" source="{src}" target="{dst}">'
                 f'<mxGeometry relative="1" as="geometry">{arr}</mxGeometry></mxCell>')

PURPLE, ORANGE, GREEN, MAGENTA, PINK, RED = "#8C4FFF", "#ED7100", "#7AA116", "#C925D1", "#E7157B", "#DD344C"

# ---------------------------------------------------------------- titulo y grupos
vertex("Arquitectura final en AWS · EcoRAEE (todos los microservicios en AWS Fargate)",
       "text;html=1;align=center;verticalAlign=middle;fontSize=26;fontStyle=1;fontColor=#232F3E;", 530, 30, 1600, 50)
vertex("Región us-east-1 (N. Virginia)", GROUP.format(gr="group_region", stroke="#00A4A6", fill="none", font="#147EBA")
       + "dashed=1;", 40, 110, 2230, 1500)
vertex("VPC 10.0.0.0/16", GROUP.format(gr="group_vpc2", stroke=PURPLE, fill="none", font=PURPLE), 300, 150, 1450, 880)
# Dos subredes públicas, una por zona (PublicSubnetA/B en ecoraee-ecs.yaml), cada una con su NAT Gateway.
vertex("Subred pública a<br>10.0.1.0/24", GROUP.format(gr="group_public_subnet", stroke=GREEN, fill="#F2F6E8", font="#248814")
       + "fontSize=12;", 320, 200, 165, 800)
vertex("Subred pública b<br>10.0.2.0/24", GROUP.format(gr="group_public_subnet", stroke=GREEN, fill="#F2F6E8", font="#248814")
       + "fontSize=12;", 495, 200, 165, 800)
vertex("Subredes privadas de aplicación (zona a · zona b)",
       GROUP.format(gr="group_private_subnet", stroke="#00A4A6", fill="#E6F6F7", font="#147EBA"), 690, 200, 1030, 470)
cluster = vertex("Clúster Amazon ECS · ecoraee — capacity provider FARGATE por defecto (0,25 vCPU · 512 MB por tarea, 1 a 3 tareas por servicio)",
       BOX.format(fill="#FDF5EC", stroke=ORANGE, dashed=1, font="#D05C17"), 710, 245, 990, 330)
vertex("Subredes privadas de datos (zona a · zona b)",
       GROUP.format(gr="group_private_subnet", stroke="#00A4A6", fill="#E6F6F7", font="#147EBA"), 690, 700, 1030, 300)
vertex("Mensajería desacoplada", BOX.format(fill="none", stroke=PINK, dashed=1, font=PINK), 1800, 200, 440, 560)
vertex("Seguridad, despliegue y monitoreo", BOX.format(fill="none", stroke=RED, dashed=1, font=RED), 60, 1080, 1290, 500)
vertex("Región us-west-2 (Oregón)", GROUP.format(gr="group_region", stroke="#00A4A6", fill="none", font="#147EBA") + "dashed=1;",
       2300, 1080, 330, 500)

# ---------------------------------------------------------------- entrada
users = shape("Usuarios<br>(navegador)", "users", "#232F3E", 80, 640, 64, 64)
cf = icon("Amazon CloudFront<br>HTTPS · /api/* sin caché", "cloudfront", PURPLE, 80, 420)
s3f = icon("S3 frontend<br>(privado, OAC)<br>HTML · JS · CSS", "s3", GREEN, 80, 180)
igw = shape("Internet<br>Gateway", "internet_gateway", PURPLE, 458, 118, 64, 64)  # en el borde de la VPC
alb = icon("Application Load Balancer<br>en las 2 subredes públicas<br>reglas por ruta", "elastic_load_balancing",
           PURPLE, 458, 440)
nat_a = shape("NAT Gateway<br>zona a", "nat_gateway", PURPLE, 375, 780, 64, 64)
nat_b = shape("NAT Gateway<br>zona b", "nat_gateway", PURPLE, 540, 780, 64, 64)

edge(users, cf, "HTTPS")
edge(cf, s3f, "OAC")
edge(cf, alb, "/api/*")

# ---------------------------------------------------------------- microservicios (todos Fargate)
servicios = [
    ("identidad", "Python · FastAPI<br>/api/auth · /api/catalogos<br>/api/centros · /api/destinos<br>/api/usuarios"),
    ("operacion", "Python · FastAPI<br>/api/solicitudes · /api/dispositivos<br>/api/evaluaciones · /api/movimientos<br>/api/transferencias · /api/tratamientos"),
    ("evidencias", "Node.js<br>/api/evidencias"),
    ("analitica", "Python · FastAPI<br>/api/panel · /api/alertas<br>/api/indicadores · /api/auditoria<br>/api/red"),
    ("eventos", "Node.js<br>consume la cola SQS<br>(sin rutas HTTP)"),
]
svc = {}
for k, (nombre, detalle) in enumerate(servicios):
    x = 760 + k * 190
    svc[nombre] = icon(f"<b>ecoraee-{nombre}-fg</b><br>{detalle}", "fargate", ORANGE, x, 330)

bus_y = 300
for k, nombre in enumerate(["identidad", "operacion", "evidencias", "analitica"]):
    cx = 760 + k * 190 + 32
    edge(alb, svc[nombre], "", pts=[(670, 472), (670, bus_y), (cx, bus_y)],
         extra="exitX=1;exitY=0.5;entryX=0.5;entryY=0;")
vertex("ALB → target groups tipo ip (-fg), puerto 8000", TEXT + "fontColor=#232F3E;fontStyle=2;", 690, 278, 300, 20)
vertex("Grupo EC2 ecoraee-ecs-asg en 0 instancias: ningún servicio lo usa (solo se enciende para cargar la base por Session Manager).",
       TEXT + "fontColor=#5A6B86;fontStyle=2;", 1190, 585, 520, 40)

# salida a internet por NAT
edge(svc["identidad"], nat_b, "salida a internet por el NAT<br>de su zona (ECR, Secrets Manager)", pts=[(735, 362), (735, 812)],
     dashed=True, color=PURPLE, extra="exitX=0;exitY=0.5;entryX=1;entryY=0.5;")
edge(nat_a, igw, "", pts=[(407, 150)], dashed=True, color=PURPLE, extra="exitX=0.5;exitY=0;entryX=0;entryY=0.5;")
edge(nat_b, igw, "", pts=[(572, 150)], dashed=True, color=PURPLE, extra="exitX=0.5;exitY=0;entryX=1;entryY=0.5;")

# ---------------------------------------------------------------- datos
rds = icon("<b>Amazon RDS PostgreSQL 16</b><br>db.t3.micro · Multi-AZ (principal zona a, espera zona b)<br>cifrado con KMS · copias automáticas 1 día", "rds", MAGENTA, 1000, 790)
vertex("Un esquema por servicio: identidad · operacion · evidencias · analitica<br>"
       "Usuarios svc_identidad, svc_operacion, svc_evidencias, svc_analitica:<br>"
       "cada uno escribe solo en su esquema (claves foráneas y transacciones ACID intactas).",
       TEXT, 1110, 760, 590, 70)
edge(cluster, rds, "SQL (TLS) · cada servicio con su usuario", extra="exitX=0.3253;exitY=1;entryX=0.5;entryY=0;")

s3e = icon("<b>S3 evidencias</b> · KMS<br>versionado · IA a 30 d · Glacier IR a 90 d<br>no se pueden borrar", "s3", GREEN, 1400, 1110)
edge(svc["evidencias"], s3e, "evidencias sube y baja archivos<br>(endpoint S3 de la VPC)", pts=[(1255, 362), (1255, 680), (1432, 680)],
     extra="exitX=1;exitY=0.5;entryX=0.5;entryY=0;")

# ---------------------------------------------------------------- mensajeria
sns_ev = icon("SNS ecoraee-eventos", "sns", PINK, 1850, 270)
sqs = icon("SQS ecoraee-eventos", "sqs", PINK, 1850, 450)
dlq = icon("Cola de errores (DLQ)<br>tras 3 intentos", "sqs", PINK, 2110, 450)
sns_av = icon("SNS ecoraee-avisos", "sns", PINK, 1850, 640)
mail = shape("Correo<br>(aviso de cierre)", "email", PINK, 2110, 650, 64, 48)

edge(cluster, sns_ev, "operacion publica<br>dispositivo.cerrado", dashed=True, color=PINK,
     extra="exitX=1;exitY=0.1697;entryX=0;entryY=0.5;")
edge(sns_ev, sqs, "suscripción", dashed=True, color=PINK)
edge(sqs, dlq, "tras 3 fallos", dashed=True, color=PINK)
edge(sqs, svc["eventos"], "lee mensajes", pts=[(1760, 482), (1760, 362)], dashed=True, color=PINK,
     extra="exitX=0;exitY=0.5;entryX=1;entryY=0.5;")
edge(svc["eventos"], sns_av, "avisa", pts=[(1730, 378), (1730, 672)], dashed=True, color=PINK,
     extra="exitX=1;exitY=0.75;entryX=0;entryY=0.5;")
edge(sns_av, mail, "", dashed=True, color=PINK)

# ---------------------------------------------------------------- seguridad y monitoreo
icon("Secrets Manager<br>7 secretos<br>(BD por servicio, JWT)", "secrets_manager", RED, 110, 1140)
icon("AWS KMS<br>llave del proyecto", "key_management_service", RED, 330, 1140)
icon("IAM<br>4 grupos · roles por servicio", "identity_and_access_management", RED, 560, 1140)
icon("Amazon ECR<br>5 repositorios<br>(un Dockerfile por servicio)", "ecr", ORANGE, 800, 1140)
cw = icon("CloudWatch<br>logs (30 d) · panel · 8 alarmas", "cloudwatch_2", PINK, 110, 1360)
sns_al = icon("SNS ecoraee-alarmas", "sns", PINK, 330, 1360)
icon("CloudTrail<br>auditoría de la cuenta", "cloudtrail", PINK, 560, 1360)
bud = icon("AWS Budgets<br>100 USD al mes", "budgets", GREEN, 800, 1360)
team = vertex("Correo del equipo<br>(alarmas y presupuesto)", SHAPE.format(res="email", color=PINK)
              + "labelPosition=right;verticalLabelPosition=middle;align=left;verticalAlign=middle;spacingLeft=6;", 1060, 1368, 64, 48)
edge(cw, sns_al, "", dashed=True, color=PINK)
edge(sns_al, team, "", pts=[(362, 1480), (1092, 1480)], dashed=True, color=PINK, extra="exitX=0.5;exitY=1;entryX=0.5;entryY=1;")
edge(bud, team, "", dashed=True, color=GREEN)
vertex("Las tareas Fargate leen su secreto al arrancar (Secrets Manager), bajan su imagen de ECR y envían sus logs a CloudWatch. "
       "El balanceador solo acepta tráfico de CloudFront (lista de prefijos) y SG-ECS solo abre el puerto 8000 desde el balanceador.",
       TEXT + "fontStyle=2;", 80, 1520, 1250, 40)

# ---------------------------------------------------------------- replica
rep = icon("S3 réplica<br>versionado · KMS propio", "s3", GREEN, 2433, 1300)
edge(s3e, rep, "replicación entre regiones", pts=[(2465, 1142)], dashed=True, color=GREEN,
     extra="exitX=1;exitY=0.5;entryX=0.5;entryY=0;")

xml = ('<mxfile host="app.diagrams.net"><diagram id="aws-final" name="Arquitectura AWS final">'
       '<mxGraphModel dx="1600" dy="1000" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" '
       'page="1" pageScale="1" pageWidth="2660" pageHeight="1650" math="0" shadow="0"><root>'
       '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(cells) + '</root></mxGraphModel></diagram></mxfile>')
open(out, "w", encoding="utf-8").write(xml)

# self-check: XML valido y cada arista apunta a celdas existentes
import xml.etree.ElementTree as ET
root = ET.parse(out).getroot()
ids = {c.get("id") for c in root.iter("mxCell")}
assert all(c.get("source") in ids and c.get("target") in ids for c in root.iter("mxCell") if c.get("edge"))
print("ok", len(ids), "celdas")
