"""Dibuja las tarjetas de actividad de los últimos 12 meses con datos de GitHub."""
import base64, collections, datetime as dt, json, os, pathlib, subprocess

RAIZ = pathlib.Path(__file__).resolve().parent.parent
USUARIO = os.environ.get("USUARIO", "Edu-GD")
MESES = "ene feb mar abr may jun jul ago sep oct nov dic".split()

hoy = dt.datetime.now(dt.timezone.utc).date()
a, m = (hoy.year, hoy.month - 11) if hoy.month == 12 else (hoy.year - 1, hoy.month + 1)
desde = dt.date(a, m, 1)
Q = """query($u:String!,$d:DateTime!,$h:DateTime!){user(login:$u){contributionsCollection(from:$d,to:$h){
contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
r = subprocess.run(["gh", "api", "graphql", "-f", f"query={Q}", "-f", f"u={USUARIO}", "-f", f"d={desde}T00:00:00Z",
                    "-f", f"h={hoy}T23:59:59Z"], capture_output=True, text=True, check=True)
cal = json.loads(r.stdout)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
dias = [(d["date"], d["contributionCount"]) for s in cal["weeks"] for d in s["contributionDays"]]
total = cal["totalContributions"]
# Un total casi vacío significa que GitHub no ha devuelto la actividad privada: mejor conservar la tarjeta anterior.
if total < 100:
    raise SystemExit(f"Solo {total} contribuciones: no se actualizan las tarjetas")

por_mes = collections.Counter()
for f, n in dias:
    por_mes[f[:7]] += n
claves = [f"{a + (m - 1 + i) // 12}-{(m - 1 + i) % 12 + 1:02d}" for i in range(12)]
vals = [por_mes[k] for k in claves]
activos = sum(n > 0 for _, n in dias)
racha = mejor = 0
for _, n in dias:
    racha = racha + 1 if n else 0
    mejor = max(mejor, racha)
num = lambda n: f"{n:,}".replace(",", ".")
b64 = lambda f: base64.b64encode((RAIZ / "scripts/fuentes" / f).read_bytes()).decode()
ESTILO = f"""<style>
@font-face{{font-family:A;font-weight:400;src:url(data:font/woff2;base64,{b64('texgyreadventor-regular.woff2')})}}
@font-face{{font-family:A;font-weight:700;src:url(data:font/woff2;base64,{b64('texgyreadventor-bold.woff2')})}}
text{{font-family:A,'Century Gothic',Futura,Helvetica,Arial,sans-serif;fill:#fff}}.s{{fill:#b9bcbd}}.b{{font-weight:700}}
.v{{fill:#e8eaea}}.p{{fill:#dcbd96}}
</style>"""


def barras(x0, base, ancho, alto, letra, inicial):
    paso, tope, o = ancho / 12, max(vals), []
    g = paso * .56
    for i, v in enumerate(vals):
        h, cx = max(3, v / tope * alto), x0 + paso * (i + .5)
        o.append(f'<rect class="v{" p" if v == tope else ""}" x="{cx - g / 2:.1f}" '
                 f'y="{base - h:.1f}" width="{g:.1f}" height="{h:.1f}" rx="{min(5, h / 2):.1f}"/>')
        nom = MESES[int(claves[i][5:]) - 1]
        o.append(f'<text class="s" x="{cx:.1f}" y="{base + letra * 1.6:.0f}" font-size="{letra}" text-anchor="middle">{nom[0].upper() if inicial else nom}</text>')
        if not inicial or v == tope:
            o.append(f'<text class="b" x="{cx:.1f}" y="{base - h - 10:.0f}" font-size="{letra}" text-anchor="middle">{num(v)}</text>')
    return "".join(o)


def svg(w, h, cuerpo):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
            f'<title>{num(total)} contribuciones en GitHub en los últimos 12 meses</title>{ESTILO}'
            f'<rect width="{w}" height="{h}" rx="24" fill="#16171a"/>{cuerpo}</svg>')


datos = [(num(activos), "días con actividad"), (f"{mejor} días", "mejor racha seguida")]
c = f'<text class="s" x="56" y="76" font-size="22">Últimos 12 meses</text><text class="b" x="50" y="196" font-size="116" letter-spacing="-5">{num(total)}</text><text x="56" y="240" font-size="26">contribuciones en GitHub</text>'
for i, (n, t) in enumerate(datos):
    x = 56 + i * 200
    c += f'<text class="b" x="{x}" y="336" font-size="34">{n}</text><text class="s" x="{x}" y="368" font-size="18">{t}</text>'
(RAIZ / "assets/actividad.svg").write_text(svg(1200, 424, c + barras(500, 340, 650, 230, 18, False)))
c = f'<text class="s" x="32" y="56" font-size="20">Últimos 12 meses</text><text class="b" x="28" y="148" font-size="96" letter-spacing="-4">{num(total)}</text><text x="32" y="188" font-size="23">contribuciones en GitHub</text>'
for i, (n, t) in enumerate(datos):
    x = 32 + i * 220
    c += f'<text class="b" x="{x}" y="250" font-size="30">{n}</text><text class="s" x="{x}" y="280" font-size="18">{t}</text>'
(RAIZ / "assets/actividad-movil.svg").write_text(svg(480, 560, c + barras(24, 500, 432, 150, 20, True)))
print(total, activos, mejor, dict(zip(claves, vals)))
