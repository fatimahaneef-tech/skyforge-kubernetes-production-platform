"""Regenerates the PNG architecture diagrams with official AWS / Kubernetes / CNCF icons.
Usage: pip install diagrams && python3 docs/diagrams/generate.py   (needs graphviz)"""
import os

from diagrams import Cluster, Diagram, Edge
from diagrams.aws.compute import EC2SpotInstance, EKS
from diagrams.aws.network import NLB, Route53
from diagrams.aws.security import SecretsManager
from diagrams.k8s.compute import Deploy, Pod
from diagrams.k8s.clusterconfig import HPA
from diagrams.k8s.network import Ingress
from diagrams.onprem.client import Users
from diagrams.onprem.ci import GithubActions
from diagrams.onprem.gitops import ArgoCD
from diagrams.onprem.inmemory import Redis as RedisMem
from diagrams.onprem.monitoring import Grafana, Prometheus
from diagrams.onprem.vcs import Github
from diagrams.onprem.security import Trivy
from diagrams.programming.language import Python

os.chdir(os.path.dirname(os.path.abspath(__file__)))

GRAPH = {"fontsize": "22", "fontname": "Helvetica-Bold", "bgcolor": "white", "pad": "0.6", "nodesep": "0.7", "ranksep": "1.1", "splines": "spline"}
NODE = {"fontsize": "13", "fontname": "Helvetica"}
EDGE = {"color": "#5B6B8C", "penwidth": "1.6"}

def cl(color):
    return {"bgcolor": color, "fontsize": "15", "fontname": "Helvetica-Bold", "pencolor": "#C9D2E3", "style": "rounded", "margin": "18"}

# 1 ---------------------------------------------------------------- architecture
with Diagram("Skyforge  -  Production Kubernetes platform on Amazon EKS", filename="architecture", show=False,
             direction="LR", graph_attr=GRAPH, node_attr=NODE, edge_attr=EDGE, outformat="png"):
    users = Users("Shoppers")
    dev = Github("Git: single source\nof truth")
    with Cluster("AWS  ·  eu-west-1  ·  3 Availability Zones", graph_attr=cl("#FFF8EF")):
        dns = Route53("Route 53")
        nlb = NLB("Network LB")
        secrets = SecretsManager("Secrets Manager")
        with Cluster("Amazon EKS 1.31  (private subnets)", graph_attr=cl("#F1F6FF")):
            eks = EKS("Control plane")
            with Cluster("Platform add-ons (GitOps-managed)", graph_attr=cl("#FFFFFF")):
                argocd = ArgoCD("Argo CD")
                prom = Prometheus("Prometheus\n+ SLO alerts")
                graf = Grafana("Grafana")
                ingress = Ingress("ingress-nginx")
            with Cluster("skyforge-prod namespace  ·  PSA restricted  ·  default-deny", graph_attr=cl("#EEFBF3")):
                web = Deploy("storefront")
                api = Deploy("orders-api\n(canary rollout)")
                api_hpa = HPA("HPA")
                redis = RedisMem("Redis\n(replication)")
                worker = Pod("order-worker\n0 → 30 pods")
                keda = HPA("KEDA\nqueue scaler")
            with Cluster("Karpenter node pools", graph_attr=cl("#FFFFFF")):
                spot = EC2SpotInstance("Spot + Graviton\nconsolidated")
    users >> dns >> nlb >> ingress
    ingress >> web
    ingress >> api
    api_hpa >> Edge(style="dashed") >> api
    api >> Edge(label="LPUSH order") >> redis
    redis >> Edge(label="BRPOP") >> worker
    keda >> Edge(style="dashed", label="queue length") >> worker
    secrets >> Edge(style="dotted", label="External Secrets") >> redis
    dev >> Edge(color="#EF7B4D", label="sync") >> argocd >> Edge(color="#EF7B4D") >> eks
    prom >> graf
    api >> Edge(style="dotted", color="#E6522C") >> prom
    eks >> Edge(style="dashed") >> spot

# 2 ---------------------------------------------------------------- delivery pipeline
with Diagram("Commit to production  -  secure GitOps delivery", filename="gitops-flow", show=False,
             direction="LR", graph_attr=GRAPH, node_attr=NODE, edge_attr=EDGE, outformat="png"):
    code = Python("Developer\ncommit")
    with Cluster("GitHub Actions  ·  ci-apps", graph_attr=cl("#F1F6FF")):
        test = GithubActions("pytest\n+ hadolint")
        build = GithubActions("buildx\namd64 + arm64")
        scan = Trivy("Trivy\nHIGH/CRITICAL gate")
        sign = GithubActions("cosign keyless\n+ SBOM + provenance")
    registry = Github("GHCR\nsigned images")
    with Cluster("Git (desired state)", graph_attr=cl("#FFF8EF")):
        devov = Github("overlays/dev\nauto-commit")
        prodov = Github("overlays/prod\nreviewed PR")
    with Cluster("Amazon EKS", graph_attr=cl("#EEFBF3")):
        argo = ArgoCD("Argo CD\nApplicationSet")
        kyv = Pod("Kyverno\nverify signature")
        canary = Deploy("Argo Rollouts\n20% → 50% → 100%")
        prom = Prometheus("Prometheus\nanalysis gate")
    code >> test >> build >> scan >> sign >> registry
    sign >> Edge(label="bump tag") >> devov
    devov >> Edge(style="dashed", label="promote PR") >> prodov
    devov >> argo
    prodov >> argo
    argo >> kyv >> canary
    canary >> Edge(style="dashed", label="success rate ≥ 99%") >> prom

# 3 ---------------------------------------------------------------- autoscaling
with Diagram("Three layers of autoscaling", filename="autoscaling", show=False,
             direction="LR", graph_attr=GRAPH, node_attr=NODE, edge_attr=EDGE, outformat="png"):
    users = Users("Traffic spike")
    with Cluster("Pods: HPA (CPU)", graph_attr=cl("#F1F6FF")):
        api = Deploy("orders-api\n3 → 20")
    with Cluster("Events: KEDA (queue length)", graph_attr=cl("#EEFBF3")):
        q = RedisMem("orders:queue")
        workers = Pod("order-worker\n1 → 30\n(0 in dev)")
    with Cluster("Nodes: Karpenter", graph_attr=cl("#FFF8EF")):
        nodes = EC2SpotInstance("right-sized\nSpot / Graviton")
    users >> api >> q >> Edge(label="1 pod per 20 orders") >> workers
    workers >> Edge(style="dashed", label="pending pods") >> nodes
    api >> Edge(style="dashed") >> nodes
print("diagrams written")
