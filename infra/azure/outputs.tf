output "resource_group" {
  value = azurerm_resource_group.main.name
}

output "cluster" {
  value = azurerm_kubernetes_cluster.main.name
}

output "registry" {
  value = azurerm_container_registry.main.login_server
}

output "registry_name" {
  value = azurerm_container_registry.main.name
}
