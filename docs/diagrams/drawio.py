"""Writes skyforge.drawio: editable draw.io / diagrams.net versions of the diagrams (open at app.diagrams.net)."""
import itertools
import os
from xml.sax.saxutils import escape

_ids = itertools.count(2)
AWS = ("sketch=0;outlineConnect=0;fontColor=#232F3E;strokeColor=#ffffff;dashed=0;verticalLabelPosition=bottom;"
       "verticalAlign=top;align=center;html=1;fontSize=12;fontStyle=0;aspect=fixed;shape=mxgraph.aws4.resourceIcon;")
K8S = ("aspect=fixed;html=1;dashed=0;whiteSpace=wrap;fillColor=#2875E2;strokeColor=#ffffff;verticalLabelPosition=bottom;"
       "verticalAlign=top;align=center;fontSize=12;shape=mxgraph.kubernetes.icon;")
GROUP = ("html=1;whiteSpace=wrap;fontSize=13;fontStyle=1;container=0;pointerEvents=0;collapsible=0;recursiveResize=0;"
         "shape=mxgraph.aws4.group;verticalAlign=top;align=left;spacingLeft=30;dashed=0;")


class Page:
    def __init__(self, name, w, h):
        self.name, self.w, self.h, self.cells = name, w, h, []

    def add(self, label, style, x, y, w, h):
        cid = f"c{next(_ids)}"
        self.cells.append(f'<mxCell id="{cid}" value="{escape(label.replace(chr(10), "<br>"), {chr(34): "&quot;"})}" style="{style}" vertex="1" parent="1">'
                          f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        return cid

    def aws(self, label, icon, color, x, y, s=60):
        return self.add(label, AWS + f"fillColor={color};resIcon=mxgraph.aws4.{icon};", x, y, s, s)

    def k8s(self, label, icon, x, y, s=56):
        return self.add(label, K8S + f"prIcon={icon};", x, y, s, s)

    def box(self, label, fill, x, y, w=150, h=56, font="#FFFFFF"):
        return self.add(label, f"rounded=1;arcSize=14;whiteSpace=wrap;html=1;fillColor={fill};strokeColor=none;fontColor={font};"
                               "fontSize=13;fontStyle=1;shadow=1;", x, y, w, h)

    def lane(self, label, fill, stroke, x, y, w, h):
        return self.add(label, f"rounded=1;arcSize=3;whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};dashed=1;"
                               "verticalAlign=top;align=left;spacingLeft=12;spacingTop=6;fontSize=13;fontStyle=1;fontColor=#1B2A4A;", x, y, w, h)

    def group(self, label, icon, stroke, x, y, w, h):
        return self.add(label, GROUP + f"grIcon=mxgraph.aws4.{icon};strokeColor={stroke};fillColor=none;fontColor={stroke};", x, y, w, h)

    def edge(self, a, b, label="", dashed=False, color="#5B6B8C"):
        cid = f"e{next(_ids)}"
        style = (f"edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=block;endFill=1;strokeWidth=2;strokeColor={color};"
                 f"fontSize=11;fontColor=#3D4A66;labelBackgroundColor=#FFFFFF;{'dashed=1;' if dashed else ''}")
        self.cells.append(f'<mxCell id="{cid}" value="{escape(label)}" style="{style}" edge="1" parent="1" source="{a}" target="{b}">'
                          '<mxGeometry relative="1" as="geometry"/></mxCell>')

    def xml(self):
        return (f'<diagram id="{self.name.lower().replace(" ", "-")}" name="{self.name}"><mxGraphModel dx="1400" dy="900" grid="1" gridSize="10" '
                f'guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{self.w}" pageHeight="{self.h}" '
                f'math="0" shadow="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>{"".join(self.cells)}</root></mxGraphModel></diagram>')


# ------------------------------------------------------------------ page 1: architecture
p = Page("Architecture", 1800, 1000)
p.add("Skyforge · production Kubernetes platform on Amazon EKS", "text;html=1;fontSize=24;fontStyle=1;fontColor=#0B1020;", 40, 10, 900, 40)
git = p.box("GitHub repo\n(desired state)", "#24292F", 30, 120, 160, 60)
ghcr = p.box("GHCR\nsigned images", "#24292F", 30, 220, 160, 60)
users = p.add("Shoppers", "sketch=0;outlineConnect=0;fontColor=#232F3E;fillColor=#232F3E;strokeColor=none;dashed=0;verticalLabelPosition=bottom;"
              "verticalAlign=top;align=center;html=1;fontSize=12;aspect=fixed;shape=mxgraph.aws4.users;", 70, 470, 60, 60)
p.group("AWS Cloud · eu-west-1", "group_aws_cloud_alt", "#232F3E", 220, 60, 1550, 900)
r53 = p.aws("Route 53", "route_53", "#8C4FFF", 260, 470)
p.group("VPC · 3 AZs · public / private / intra subnets", "group_vpc", "#248814", 360, 100, 1180, 830)
nlb = p.aws("Network LB", "elastic_load_balancing", "#8C4FFF", 400, 470)
p.lane("Amazon EKS 1.31", "#F1F6FF", "#7EA6E0", 520, 130, 1000, 780)
p.aws("", "eks", "#ED7100", 1450, 140, 48)
p.lane("Platform add-ons · reconciled by Argo CD", "#FFFFFF", "#C9D2E3", 545, 175, 950, 150)
argo = p.box("Argo CD", "#EF7B4D", 570, 225, 120)
p.box("Kyverno", "#1F6FB2", 705, 225, 110)
prom = p.box("Prometheus", "#E6522C", 830, 225, 120)
graf = p.box("Grafana", "#F46800", 965, 225, 110)
p.box("Argo Rollouts", "#EF7B4D", 1090, 225, 120)
p.box("External Secrets", "#3D5AFE", 1225, 225, 130)
p.box("cert-manager", "#2E7D32", 1370, 225, 110)
p.lane("Namespace skyforge-prod · PSA restricted · default-deny NetworkPolicies", "#EEFBF3", "#7CCB99", 545, 350, 950, 340)
ing = p.k8s("ingress-nginx", "ing", 580, 480)
web = p.k8s("storefront\n(HPA 3→6)", "deploy", 740, 400)
api = p.k8s("orders-api\ncanary Rollout\n(HPA 3→20)", "deploy", 740, 560)
redis = p.box("Redis\nreplication + Sentinel", "#DC382D", 960, 565, 170, 56)
keda = p.box("KEDA\nqueue scaler", "#326CE5", 1210, 420, 140, 56)
worker = p.k8s("order-worker\n1 → 30 pods", "pod", 1250, 565)
p.lane("Compute · Karpenter NodePool (Spot + On-Demand, arm64 + amd64, consolidation)", "#FFF8EF", "#F2B880", 545, 720, 950, 170)
n1 = p.aws("Graviton Spot", "ec2", "#ED7100", 620, 775)
p.aws("x86 Spot", "ec2", "#ED7100", 800, 775)
p.aws("On-Demand fallback", "ec2", "#ED7100", 980, 775)
p.aws("System node group", "ec2", "#ED7100", 1180, 775)
sm = p.aws("Secrets Manager", "secrets_manager", "#DD344C", 1600, 560)
p.edge(users, r53); p.edge(r53, nlb); p.edge(nlb, ing)
p.edge(ing, web); p.edge(ing, api)
p.edge(api, redis, "LPUSH order"); p.edge(redis, worker, "BRPOP")
p.edge(keda, worker, "queue length", dashed=True)
p.edge(sm, redis, "External Secrets", dashed=True, color="#DD344C")
p.edge(git, argo, "sync", color="#EF7B4D")
p.edge(ghcr, n1, "pull signed images", dashed=True)
p.edge(api, prom, "/metrics", dashed=True, color="#E6522C")
p.edge(prom, graf)

# ------------------------------------------------------------------ page 2: delivery
d = Page("GitOps delivery", 1800, 700)
d.add("Commit to production · secure GitOps delivery", "text;html=1;fontSize=24;fontStyle=1;fontColor=#0B1020;", 40, 10, 900, 40)
d.lane("GitHub Actions · ci-apps", "#F1F6FF", "#7EA6E0", 200, 70, 880, 150)
c = d.box("Developer\ncommit / PR", "#0B1020", 30, 120, 140, 56)
steps = [("pytest +\nhadolint", "#2088FF"), ("buildx\namd64 + arm64", "#2088FF"), ("Trivy gate\nHIGH / CRITICAL", "#1904DA"),
         ("SBOM +\nprovenance", "#2088FF"), ("cosign\nkeyless sign", "#F59E0B")]
prev = c
for i, (label, color) in enumerate(steps):
    cur = d.box(label, color, 220 + i * 170, 120, 150, 60)
    d.edge(prev, cur)
    prev = cur
reg = d.box("GHCR\nsigned images", "#24292F", 1130, 120, 150, 60)
d.edge(prev, reg)
d.lane("Git · desired state", "#FFF8EF", "#F2B880", 200, 260, 880, 130)
devo = d.box("k8s/overlays/dev\nbot commit", "#24292F", 260, 305, 180, 56)
prodo = d.box("k8s/overlays/prod\nreviewed PR", "#24292F", 640, 305, 180, 56)
d.edge(prev, devo, "bump image tag")
d.edge(devo, prodo, "promotion PR", dashed=True)
d.lane("Amazon EKS", "#EEFBF3", "#7CCB99", 200, 430, 1400, 160)
argo2 = d.box("Argo CD\nApplicationSet", "#EF7B4D", 240, 490, 170, 60)
kyv = d.box("Kyverno\nverify signature", "#1F6FB2", 480, 490, 170, 60)
roll = d.box("Argo Rollouts\n20% → 50% → 100%", "#EF7B4D", 720, 490, 190, 60)
prom2 = d.box("Prometheus analysis\nsuccess rate ≥ 99%", "#E6522C", 980, 490, 200, 60)
done = d.box("Promoted\n(or auto-rollback)", "#2E7D32", 1250, 490, 180, 60)
d.edge(devo, argo2); d.edge(prodo, argo2); d.edge(argo2, kyv); d.edge(kyv, roll)
d.edge(roll, prom2, dashed=True); d.edge(prom2, done)

out = f'<mxfile host="app.diagrams.net" type="device">{p.xml()}{d.xml()}</mxfile>'
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "skyforge.drawio")
open(path, "w", encoding="utf-8").write(out)
print("wrote", path)
