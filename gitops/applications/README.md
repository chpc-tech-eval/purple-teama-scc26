# Argo CD Applications

The `root` Application (`gitops/bootstrap/root-application.yaml`) watches this directory on `dev`.
Every `Application` manifest added here is picked up and reconciled automatically.

Planned, in README order: `cinder-csi` (step 15), `cert-manager`, `traefik` (Part F), then monitoring (Week 3).
Plain `.md` files are ignored by Argo CD, so this file is safe to keep.
