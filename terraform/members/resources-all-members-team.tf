# A team holding every organization member, so the whole membership can be
# mentioned or granted access in one place. Its membership is derived from
# org.tfvars and is not edited directly.
resource "github_team" "all_members_team" {
  name        = "dc-all-members"
  description = "All Django Commons members. Managed automatically from org.tfvars."
  privacy     = "closed"
}

resource "github_team_members" "all_members_team_members" {
  team_id = github_team.all_members_team.id

  dynamic "members" {
    # local.users is every member, admin and super-admin whose GitHub login exists.
    for_each = local.users

    content {
      username = members.key
      # GitHub reports organization owners as team maintainers whatever role is
      # requested, so declaring them as members would never converge. Admins are
      # maintainers too, as they are on the project teams.
      role = contains(setunion(var.admins, var.super_admins), members.key) ? "maintainer" : "member"
    }
  }

  # Add people to the team only once they are organization members.
  depends_on = [github_membership.this]
}
