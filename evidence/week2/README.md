
## Pod CIDR
- podSubnet 10.244.0.0/16
- Verified no overlap with: 10.20.10.0/24, 10.20.20.0/24, 10.20.99.0/24, service range 10.96.0.0/12,
  OpenStack subnets (`openstack subnet list`: only the team subnets plus 154.114.52.0/24, 154.114.54.0/24
  and an IPv6 /64), node routes (`ip route`) or DNS servers (10.20.10.10, 1.1.1.1).


## Cilium status and tests:
```
✅ [cilium-test-1] All 70 tests (590 actions) successful, 68 tests skipped, 1 scenarios skipped.
[rocky@k8s-cp-01 ~]$ cilium version
cilium-cli: v0.20.3 compiled with go1.27.3 on linux/amd64
cilium image (default): v1.20.3
cilium image (stable): v1.20.5
cilium image (running): 1.20.1
[rocky@k8s-cp-01 ~]$ cilium status
    /¯¯\
 /¯¯\__/¯¯\    Cilium:             OK
 \__/¯¯\__/    Operator:           OK
 /¯¯\__/¯¯\    Envoy DaemonSet:    OK
 \__/¯¯\__/    Hubble Relay:       disabled
    \__/       ClusterMesh:        disabled

DaemonSet              cilium                   Desired: 3, Ready: 3/3, Available: 3/3
DaemonSet              cilium-envoy             Desired: 3, Ready: 3/3, Available: 3/3
Deployment             cilium-operator          Desired: 1, Ready: 1/1, Available: 1/1
Containers:            cilium                   Running: 3
                       cilium-envoy             Running: 3
                       cilium-operator          Running: 1
                       clustermesh-apiserver    
                       hubble-relay             
Cluster Pods:          10/10 managed by Cilium
Helm chart version:    1.20.1
Image versions         cilium             quay.io/cilium/cilium:v1.20.1@sha256:ae9ea21f7427fe24bc6ea7247eb552157a1b0a431744045d3f641545ca71d11b: 3
                       cilium-envoy       quay.io/cilium/cilium-envoy:v1.37.5-1786810558-766ccfb37260a43e9d228837aa84ce3faf9f64e7@sha256:75b8094c7127736a2ffd2dce3945e0931cb6df21b0372ff661940eca26730b91: 3
                       cilium-operator    quay.io/cilium/operator-generic:v1.20.1@sha256:6c3885fc7b629099fdbe2a5c87869c86feb825fa18fae299eac0f61918d16ecf: 1
[rocky@k8s-cp-01 ~]$ 
```

## Argo CD + Sealed Secrets (Part D)
Pinned: Argo CD `v3.5.7` (non-HA), Sealed Secrets `v0.39.1`. Git SHA used: `<git rev-parse --short HEAD>`

Run on `k8s-cp-01`, then paste the output below:
```
kubectl -n argocd get pods
kubectl -n kube-system get deployment sealed-secrets-controller
kubectl -n argocd get applications
kubectl -n argocd get application root -o jsonpath='{.spec.source.repoURL} {.spec.source.targetRevision} {.spec.source.path}{"\n"}'
```
Run on the workstation (public certificate only):
```
openssl x509 -in ~/.config/scc26-secrets/purple-teama-sealed-secrets.cert -noout -subject -dates
grep -c 'PRIVATE KEY' ~/.config/scc26-secrets/purple-teama-sealed-secrets.cert   # must print 0
```

## Cinder CSI (Part E)
Pinned: chart `openstack-cinder-csi` 2.36.2. Git SHA used: `<git rev-parse --short HEAD>`
Run on `k8s-cp-01`, then paste the output below:
```
kubectl -n argocd get applications
kubectl -n kube-system get pods | grep -i cinder
kubectl get storageclass
```
Confirm on the workstation that the committed file is a SealedSecret and holds no plaintext:
```
grep -c '^kind: SealedSecret' gitops/resources/cinder-csi/cinder-csi-cloud-config-sealed.yaml   # must print 1
```

### Persistence test (write, recreate, read)
```
kubectl -n storage-test get pvc,pv
kubectl -n storage-test exec deploy/marker -- sh -c 'echo "scc26-$(date -u +%FT%TZ)" > /data/marker; cat /data/marker'
kubectl -n storage-test delete pod -l app=marker
kubectl -n storage-test get pods -w
kubectl -n storage-test exec deploy/marker -- cat /data/marker      # must print the SAME marker
```
Paste output here.

## Traefik, cert-manager, DNS and TLS (Part F)
Pinned: cert-manager v1.20.2, Traefik chart 41.1.1. TLS is issued by a team-internal CA (`scc26-ca`), served over NodePort 30443.
```
kubectl -n cert-manager get pods
kubectl -n traefik get pods,svc
kubectl get ingress -A
kubectl get certificate -A
```
Browser-path proof from the workstation over the VPN (DNS -> TLS -> Traefik -> Service -> Pod):
```
curl -sv --resolve smoke.purple-teama.scc26.lan:30443:10.20.20.21 https://smoke.purple-teama.scc26.lan:30443/ -k 2>&1 | grep -E 'issuer|subject|scc26-smoke-ok'
```
Paste output here.

## GitOps behaviour (Part G)
1. Git change: `replicas: 1` to `2` in `gitops/resources/ingress-smoke/smoke.yaml` on a feature branch, merged to `dev`. Paste `kubectl -n ingress-smoke get deploy` before and after.
2. Drift (only if instructed): `kubectl -n ingress-smoke scale deploy smoke --replicas=3`, then show Argo self-heal back to 2. Paste output.

## Week-2 acceptance gate
| Gate | Status | Proof |
| --- | --- | --- |
| Runtime | `<fill>` | containerd + `crictl info` on all nodes |
| kubeadm | `<fill>` | `/readyz` via HAProxy |
| Nodes | `<fill>` | CP + 2 workers registered |
| Cilium | done | connectivity test above |
| Argo | `<fill>` | root app on `dev` |
| Sealed Secrets | `<fill>` | controller healthy, cert has no private key |
| Cinder | `<fill>` | persistence test above |
| Ingress | `<fill>` | curl output above |
| GitOps | `<fill>` | replica change reconciled |
| PR | `<fill>` | merged into `dev` |
