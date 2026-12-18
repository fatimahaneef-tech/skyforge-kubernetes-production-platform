.PHONY: help test lint validate render up down load tf-fmt diagrams

help:            ## Show targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-12s %s\n", $$1, $$2}'

test:            ## Unit tests for both Python services
	cd apps/orders-api && pip install -q -r requirements-dev.txt && pytest -q
	cd apps/order-worker && pip install -q -r requirements-dev.txt && pytest -q

lint:            ## Dockerfiles, workflows, Terraform formatting
	hadolint apps/*/Dockerfile
	actionlint
	terraform -chdir=infra/terraform fmt -check -recursive

render:          ## Render both overlays into ./rendered
	mkdir -p rendered && for e in dev prod; do kustomize build k8s/overlays/$$e > rendered/$$e.yaml; done

validate: render ## Schema-check every manifest and run the Kyverno policies
	kubeconform -strict -summary -kubernetes-version 1.31.0 -schema-location default \
	  -schema-location 'https://raw.githubusercontent.com/datreeio/CRDs-catalog/main/{{.Group}}/{{.ResourceKind}}_{{.ResourceAPIVersion}}.json' \
	  rendered/*.yaml platform/karpenter platform/cluster-config gitops/bootstrap gitops/argocd
	kyverno apply $$(grep -L verify-image platform/kyverno-policies/*.yaml | grep -v kustomization) \
	  --resource rendered/dev.yaml --resource rendered/prod.yaml --values-file tests/policies/values.yaml

up:              ## Run the whole stack on a local kind cluster
	./local/up.sh

down:            ## Delete the local cluster
	./local/down.sh

load:            ## Fire 500 orders at the local cluster and watch KEDA scale the workers
	for i in $$(seq 1 500); do curl -s -o /dev/null -X POST http://skyforge-dev.example.com:8080/api/orders \
	  -H 'content-type: application/json' -d '{"customer":"load","items":[{"sku":"kube-mug","qty":1,"price":14}]}' & done; wait
	kubectl -n skyforge-dev get hpa,scaledobject,pods

tf-fmt:          ## Format Terraform
	terraform -chdir=infra/terraform fmt -recursive

diagrams:        ## Regenerate architecture diagrams (needs graphviz + pip install diagrams)
	python3 docs/diagrams/generate.py
