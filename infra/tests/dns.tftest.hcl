# Offline plan tests for the production records (dns.tf): `tofu test` from infra/.
# prevent_destroy cannot be seen in a plan, so scripts/check_infra.py pins it instead.
#
# Providers are mocked: no Cloudflare account, no token. These tests repeat every production
# value on purpose. A change to the live site's DNS or to email has to be made here as well as
# in dns.tf, so it can only happen as a deliberate, reviewed edit to both.

mock_provider "google" {
  mock_data "google_project" {
    defaults = {
      number = "123456789012"
    }
  }
  mock_resource "google_service_account" {
    defaults = {
      name  = "projects/test-site-project/serviceAccounts/site-mocked@test-site-project.iam.gserviceaccount.com"
      email = "site-mocked@test-site-project.iam.gserviceaccount.com"
    }
  }
  mock_resource "google_iam_workload_identity_pool" {
    defaults = {
      name = "projects/123456789012/locations/global/workloadIdentityPools/github-actions"
    }
  }
}

mock_provider "google-beta" {}

mock_provider "cloudflare" {}

# kphutt.com's ownership token and mappings (site-domain.tf), in the shape Google returns:
# the token is "<label> <target>", the apex mapping asks for Google's eight addresses and
# www for one CNAME. tests/site-domain.tftest.hcl tests them; here they only have to plan.
override_data {
  target = data.google_site_verification_token.apex
  values = {
    token = "abc123def gv-mockedapex.dv.googlehosted.com"
  }
}

override_resource {
  target = google_cloud_run_domain_mapping.apex
  values = {
    status = [{
      conditions          = []
      observed_generation = 1
      mapped_route_name   = "site"
      resource_records = [
        { name = "", type = "A", rrdata = "216.239.32.21" },
        { name = "", type = "A", rrdata = "216.239.34.21" },
        { name = "", type = "A", rrdata = "216.239.36.21" },
        { name = "", type = "A", rrdata = "216.239.38.21" },
        { name = "", type = "AAAA", rrdata = "2001:4860:4802:32::15" },
        { name = "", type = "AAAA", rrdata = "2001:4860:4802:34::15" },
        { name = "", type = "AAAA", rrdata = "2001:4860:4802:36::15" },
        { name = "", type = "AAAA", rrdata = "2001:4860:4802:38::15" },
      ]
    }]
  }
}

override_resource {
  target = google_cloud_run_domain_mapping.www
  values = {
    status = [{
      conditions          = []
      observed_generation = 1
      mapped_route_name   = "site"
      resource_records = [
        { name = "www", type = "CNAME", rrdata = "ghs.googlehosted.com." },
      ]
    }]
  }
}

# explorables.kphutt.com's mapping (explorables.tf) asks for one CNAME, as www does.
# tests/explorables.tftest.hcl tests it; here it only has to plan.
override_resource {
  target = google_cloud_run_domain_mapping.explorables
  values = {
    status = [{
      conditions          = []
      observed_generation = 1
      mapped_route_name   = "explorables"
      resource_records = [
        { name = "explorables", type = "CNAME", rrdata = "ghs.googlehosted.com." },
      ]
    }]
  }
}

# explainables.kphutt.com's mapping (explorables.tf) asks for one CNAME, as explorables does.
override_resource {
  target = google_cloud_run_domain_mapping.explainables
  values = {
    status = [{
      conditions          = []
      observed_generation = 1
      mapped_route_name   = "explorables"
      resource_records = [
        { name = "explainables", type = "CNAME", rrdata = "ghs.googlehosted.com." },
      ]
    }]
  }
}

# explainers.kphutt.com's mapping (explorables.tf) asks for one CNAME, as explorables does.
override_resource {
  target = google_cloud_run_domain_mapping.explainers
  values = {
    status = [{
      conditions          = []
      observed_generation = 1
      mapped_route_name   = "explorables"
      resource_records = [
        { name = "explainers", type = "CNAME", rrdata = "ghs.googlehosted.com." },
      ]
    }]
  }
}

variables {
  apex_verification_expected = "abc123def gv-mockedapex.dv.googlehosted.com"
  project_id                 = "test-site-project"
  region                     = "us-west1"
  github_repository          = "example/site"
  github_repository_id       = "42"
  billing_account            = "000000-000000-000000"
  alert_email                = "alerts@example.com"
  cloudflare_zone_id         = "0123456789abcdef0123456789abcdef"
  # `tofu test` cannot run import blocks.
  import_production_dns = false
}

run "the_production_records_are_exactly_these" {
  command = plan

  assert {
    condition     = length(cloudflare_dns_record.web) == 9 && length(cloudflare_dns_record.mail) == 10 && length(cloudflare_dns_record.services) == 4 && length(cloudflare_dns_record.identity) == 1
    error_message = "The zone has 24 production records: web (4 apex A, 4 apex AAAA, www), mail (7 MX, 3 TXT), services (lodestar, explorables, explainables, explainers) and identity (the Bluesky handle)."
  }
  assert {
    condition = toset([for r in values(cloudflare_dns_record.services) : "${r.name} ${r.type} ${r.content}"]) == toset([
      "lodestar.kphutt.com CNAME ghs.googlehosted.com",
      "explorables.kphutt.com CNAME ghs.googlehosted.com",
      "explainables.kphutt.com CNAME ghs.googlehosted.com",
      "explainers.kphutt.com CNAME ghs.googlehosted.com",
    ])
    error_message = "A service record's name, type or value changed. Change it here and in dns.tf, in review."
  }
  assert {
    condition = toset([for r in values(cloudflare_dns_record.identity) : "${r.name} ${r.type} ${r.content}"]) == toset([
      "_atproto.kphutt.com TXT \"did=did:plc:25m67qcipzldd2mitkbaqth4\"",
    ])
    error_message = "The Bluesky handle record's name, type or DID changed. Change it here and in dns.tf, in review. A new DID points the handle at another account."
  }
  assert {
    condition     = cloudflare_dns_record.services["lodestar"].proxied == false && cloudflare_dns_record.services["lodestar"].priority == null
    error_message = "lodestar.kphutt.com is DNS only, and a CNAME has no priority."
  }
  assert {
    condition = toset([for r in values(cloudflare_dns_record.web) : "${r.name} ${r.type} ${r.content}"]) == toset([
      "kphutt.com A 216.239.32.21",
      "kphutt.com A 216.239.34.21",
      "kphutt.com A 216.239.36.21",
      "kphutt.com A 216.239.38.21",
      "kphutt.com AAAA 2001:4860:4802:32::15",
      "kphutt.com AAAA 2001:4860:4802:34::15",
      "kphutt.com AAAA 2001:4860:4802:36::15",
      "kphutt.com AAAA 2001:4860:4802:38::15",
      "www.kphutt.com CNAME ghs.googlehosted.com",
    ])
    error_message = "A web record's name, type or value changed. Change it here and in dns.tf, in review."
  }
  assert {
    condition = toset([for r in values(cloudflare_dns_record.mail) : "${r.name} ${r.type} ${r.content}"]) == toset([
      "kphutt.com MX aspmx.l.google.com",
      "kphutt.com MX alt1.aspmx.l.google.com",
      "kphutt.com MX alt2.aspmx.l.google.com",
      "kphutt.com MX aspmx2.googlemail.com",
      "kphutt.com MX aspmx3.googlemail.com",
      "kphutt.com MX aspmx4.googlemail.com",
      "kphutt.com MX aspmx5.googlemail.com",
      "kphutt.com TXT \"v=spf1 include:_spf.google.com -all\"",
      "_dmarc.kphutt.com TXT \"v=DMARC1; p=reject;\"",
      "google._domainkey.kphutt.com TXT \"v=DKIM1; k=rsa; p=MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAjo4Mumk8p2DLXArMbS6ctGZmk/JsY/S+OhxxdIDi3whzvLg0m5AKxTKh49xDKOZPNrgwua+qtn43NSwmcovBON9SSN99MDSiHDVU8H41wAOBNKXpAEAK0oN2m9vMNjt1A0wOfbr9qr/rqUkNxSOoGvHxVPfrfllWa2jQP7LwCi3hvT4OwyqicoDkd1EZXOaG1\" \"kaKDsKvfZOwd5K1PKjviD61I3m2jqeZVYvMuI9LwOv5VbDal9I+HhjvRtKhnJVvspp+vaxAax7/9PnhtAi6b82Ef8xjdk+YmnRAsUUmblWyhJXAY7telLFQk0SYiEmfxyzG7rQcrB2mqM8OxNrAhwIDAQAB\"",
    ])
    error_message = "A mail record's name, type or value changed. Change it here and in dns.tf, in review."
  }
  assert {
    condition = {
      for k, r in cloudflare_dns_record.mail : k => r.priority if r.type == "MX"
      } == {
      "mx-aspmx"  = 10
      "mx-alt1"   = 20
      "mx-alt2"   = 20
      "mx-aspmx2" = 30
      "mx-aspmx3" = 30
      "mx-aspmx4" = 30
      "mx-aspmx5" = 30
    }
    error_message = "The MX priorities changed."
  }
  assert {
    condition     = alltrue([for r in concat(values(cloudflare_dns_record.web), values(cloudflare_dns_record.mail), values(cloudflare_dns_record.services), values(cloudflare_dns_record.identity)) : r.priority == null if r.type != "MX"])
    error_message = "Only MX records have a priority."
  }
  assert {
    condition     = alltrue([for r in concat(values(cloudflare_dns_record.web), values(cloudflare_dns_record.mail), values(cloudflare_dns_record.services), values(cloudflare_dns_record.identity)) : r.proxied == false && r.ttl == 1])
    error_message = "Production records are DNS only, with Cloudflare's automatic TTL."
  }
  assert {
    condition     = alltrue([for r in concat(values(cloudflare_dns_record.web), values(cloudflare_dns_record.mail), values(cloudflare_dns_record.services), values(cloudflare_dns_record.identity)) : r.zone_id == var.cloudflare_zone_id])
    error_message = "Production records are in the kphutt.com zone."
  }
  assert {
    condition     = alltrue([for r in concat(values(cloudflare_dns_record.web), values(cloudflare_dns_record.mail), values(cloudflare_dns_record.services), values(cloudflare_dns_record.identity)) : r.name != "next.kphutt.com" && !endswith(r.name, ".next.kphutt.com")])
    error_message = "The test name's records belong to test-domain.tf, not dns.tf."
  }
}

# A service record never touches the live site, the test name or a mail-style name. The same
# rule is pinned in scripts/check_infra.py (SERVICE_NAME), which fails a change to this list.
run "service_records_stay_off_the_live_and_test_names" {
  command = plan

  assert {
    condition = alltrue([for r in values(cloudflare_dns_record.services) :
      r.type == "CNAME" && r.content == "ghs.googlehosted.com" &&
      !contains(["kphutt.com", "www.kphutt.com", "next.kphutt.com"], r.name) &&
      !startswith(r.name, "_") && length(split(".", r.name)) == 3
    ])
    error_message = "A service record is a CNAME to ghs.googlehosted.com, one label under kphutt.com, never the apex, www or next."
  }
}

# The production records exist whether or not the test name is on, and the two sets never share
# a record.
run "the_test_name_does_not_change_the_production_records" {
  command = plan

  variables {
    test_domain_enabled = true
  }

  override_data {
    target = data.google_site_verification_token.test[0]
    values = {
      token = "abc123def.next.kphutt.com gv-mocked.domainverify.googlehosted.com"
    }
  }
  override_resource {
    target = google_cloud_run_domain_mapping.test[0]
    values = {
      status = [{
        conditions          = []
        observed_generation = 1
        mapped_route_name   = "site"
        resource_records = [
          { name = "next", type = "A", rrdata = "216.239.32.21" },
          { name = "next", type = "A", rrdata = "216.239.34.21" },
          { name = "next", type = "A", rrdata = "216.239.36.21" },
          { name = "next", type = "A", rrdata = "216.239.38.21" },
          { name = "next", type = "AAAA", rrdata = "2001:4860:4802:32::15" },
          { name = "next", type = "AAAA", rrdata = "2001:4860:4802:34::15" },
          { name = "next", type = "AAAA", rrdata = "2001:4860:4802:36::15" },
          { name = "next", type = "AAAA", rrdata = "2001:4860:4802:38::15" },
        ]
      }]
    }
  }

  assert {
    condition     = length(cloudflare_dns_record.web) == 9 && length(cloudflare_dns_record.mail) == 10 && length(cloudflare_dns_record.services) == 4 && length(cloudflare_dns_record.identity) == 1 && length(cloudflare_dns_record.test) == 8
    error_message = "Turning the test name on adds its records and leaves the production records as they are."
  }
}

# The apex and www point at exactly what their mappings ask for (site-domain.tf), so Google
# can issue and renew their certificates.
run "the_web_records_are_what_the_mappings_ask_for" {
  command = plan

  assert {
    condition     = toset([for r in values(cloudflare_dns_record.web) : "${r.type} ${lower(r.content)}" if r.name == "kphutt.com"]) == local.apex_mapping_expected && length([for r in values(cloudflare_dns_record.web) : r if r.name == "kphutt.com"]) == length(local.apex_mapping_records)
    error_message = "The apex records must be exactly local.apex_mapping_records (site-domain.tf)."
  }
  assert {
    condition     = toset([for r in values(cloudflare_dns_record.web) : "${r.type} ${lower(r.content)}" if r.name == "www.kphutt.com"]) == local.www_mapping_expected && length([for r in values(cloudflare_dns_record.web) : r if r.name == "www.kphutt.com"]) == length(local.www_mapping_records)
    error_message = "The www records must be exactly local.www_mapping_records (site-domain.tf)."
  }
  assert {
    condition     = toset([for r in values(cloudflare_dns_record.services) : "${r.type} ${lower(r.content)}" if r.name == "explorables.kphutt.com"]) == local.explorables_mapping_expected && length([for r in values(cloudflare_dns_record.services) : r if r.name == "explorables.kphutt.com"]) == length(local.explorables_mapping_records)
    error_message = "The explorables record must be exactly local.explorables_mapping_records (explorables.tf)."
  }
  assert {
    condition     = toset([for r in values(cloudflare_dns_record.services) : "${r.type} ${lower(r.content)}" if r.name == "explainables.kphutt.com"]) == local.explainables_mapping_expected && length([for r in values(cloudflare_dns_record.services) : r if r.name == "explainables.kphutt.com"]) == length(local.explainables_mapping_records)
    error_message = "The explainables record must be exactly local.explainables_mapping_records (explorables.tf)."
  }
  assert {
    condition     = toset([for r in values(cloudflare_dns_record.services) : "${r.type} ${lower(r.content)}" if r.name == "explainers.kphutt.com"]) == local.explainers_mapping_expected && length([for r in values(cloudflare_dns_record.services) : r if r.name == "explainers.kphutt.com"]) == length(local.explainers_mapping_records)
    error_message = "The explainers record must be exactly local.explainers_mapping_records (explorables.tf)."
  }
}

run "production_records_need_a_zone_id" {
  command = plan

  variables {
    cloudflare_zone_id = ""
  }

  expect_failures = [cloudflare_dns_record.web, cloudflare_dns_record.mail, cloudflare_dns_record.services, cloudflare_dns_record.identity, cloudflare_dns_record.apex_verification]
}
