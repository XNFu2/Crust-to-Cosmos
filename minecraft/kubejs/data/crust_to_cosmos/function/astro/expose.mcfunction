# Repeatable interaction only. Keep the permanent engineering milestones.
advancement revoke @s only crust_to_cosmos:astro/expose
execute if items entity @s weapon.mainhand crust_to_cosmos:orbital_cartridge if function crust_to_cosmos:astro/spend run give @s crust_to_cosmos:orbital_sample 4
