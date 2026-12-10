# A team holding the admins of every project repository, so all project admins
# can be reached in one place. Its membership is derived from the admins lists in
# repositories.tfvars and is not edited directly.
resource "github_team" "project_admins_team" {
  name        = "dc-project-admins"
  description = "Admins of all Django Commons projects. Managed automatically from repositories.tfvars."
  privacy     = "closed"
}

resource "github_team_members" "project_admins_team_members" {
  # The provider requires at least one member, and an organization with no project
  # repositories (such as the test organization) has no project admins.
  count = length(local.project_admins) > 0 ? 1 : 0

  team_id = github_team.project_admins_team.id

  dynamic "members" {
    for_each = local.project_admins

    content {
      username = members.value
      role     = contains(local.admins, members.value) ? "maintainer" : "member"
    }
  }
}
