# Local Values
# https://www.terraform.io/language/values/locals

data "github_team" "admins_team" {
  slug = "Admins"
}

locals {
  project_repositories = {
    for repository_key, repository in var.repositories : repository_key => repository
    if !repository.is_django_commons_repo
  }

  admins = data.github_team.admins_team.members

  # Everyone who is an admin of at least one project repository. GitHub logins are
  # case-insensitive, so the same person spelled differently in two repositories
  # is kept once rather than added to a team twice.
  project_admins = toset([
    for login, spellings in {
      for admin in flatten([for repository in values(local.project_repositories) : tolist(repository.admins)]) :
      lower(admin) => admin...
    } : spellings[0]
  ])
}
