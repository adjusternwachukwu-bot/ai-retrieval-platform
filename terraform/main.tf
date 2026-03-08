terraform {
  required_version = ">= 1.5.0"

  required_providers {
    digitalocean = {
      source  = "digitalocean/digitalocean"
      version = "~> 2.34"
    }
  }
}

provider "digitalocean" {
  token = var.do_token
}

# --- Networking ---

resource "digitalocean_vpc" "main" {
  name     = "${var.project_name}-vpc"
  region   = var.region
  ip_range = "10.10.0.0/16"
}

# --- Kubernetes Cluster ---

resource "digitalocean_kubernetes_cluster" "main" {
  name     = "${var.project_name}-k8s"
  region   = var.region
  version  = var.k8s_version
  vpc_uuid = digitalocean_vpc.main.id

  node_pool {
    name       = "${var.project_name}-workers"
    size       = var.node_size
    node_count = var.node_count
    auto_scale = true
    min_nodes  = var.min_nodes
    max_nodes  = var.max_nodes

    labels = {
      service  = "ai-retrieval"
      env      = "production"
    }
  }

  maintenance_policy {
    start_time = "04:00"
    day        = "sunday"
  }
}

# --- Container Registry ---

resource "digitalocean_container_registry" "main" {
  name                   = "${var.project_name}-registry"
  subscription_tier_slug = "starter"
  region                 = var.region
}

resource "digitalocean_container_registry_docker_credentials" "main" {
  registry_name = digitalocean_container_registry.main.name
}

# --- Firewall for cluster nodes ---

resource "digitalocean_firewall" "k8s" {
  name = "${var.project_name}-fw"

  # Applied via tags on the K8s nodes
  tags = ["k8s:${digitalocean_kubernetes_cluster.main.id}"]

  inbound_rule {
    protocol         = "tcp"
    port_range       = "80"
    source_addresses = ["0.0.0.0/0", "::/0"]
  }

  inbound_rule {
    protocol         = "tcp"
    port_range       = "443"
    source_addresses = ["0.0.0.0/0", "::/0"]
  }

  inbound_rule {
    protocol         = "tcp"
    port_range       = "6443"
    source_addresses = ["0.0.0.0/0", "::/0"]
  }

  outbound_rule {
    protocol              = "tcp"
    port_range            = "1-65535"
    destination_addresses = ["0.0.0.0/0", "::/0"]
  }

  outbound_rule {
    protocol              = "udp"
    port_range            = "1-65535"
    destination_addresses = ["0.0.0.0/0", "::/0"]
  }
}

# --- Project grouping ---

resource "digitalocean_project" "main" {
  name        = var.project_name
  description = "AI Retrieval Platform - RAG system with vector search"
  purpose     = "Machine Learning / AI"
  environment = "Production"

  resources = [
    digitalocean_kubernetes_cluster.main.urn,
  ]
}
