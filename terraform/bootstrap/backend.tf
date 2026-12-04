terraform {
  backend "s3" {
    bucket       = "jadelzein-price-pipeline-tfstate-ace0533a"
    key          = "bootstrap/terraform.tfstate"
    region       = "us-east-1"
    encrypt      = true
    use_lockfile = true
  }
}
