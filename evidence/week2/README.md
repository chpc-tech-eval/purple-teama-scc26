
## Pod CIDR
- podSubnet 10.244.0.0/16
- Verified no overlap with: 10.20.10.0/24, 10.20.20.0/24, 10.20.99.0/24, service range 10.96.0.0/12,
  OpenStack subnets (`openstack subnet list`: only the team subnets plus 154.114.52.0/24, 154.114.54.0/24
  and an IPv6 /64), node routes (`ip route`) or DNS servers (10.20.10.10, 1.1.1.1).
