"""IG b5526.  Preserve the bloomery, ordinary crusher, first steel and launch totals.

Follow the two IG templates in the JAR, not the multiblock icon. The bulk furnace
and foundry take 50 + 14 industrial bricks and 7 + 8 thermal blocks. In the
ordinary brick recipe this is 16 runs (64 Al oxide, 32 Mg oxide, 16 Zr oxide,
32 refractory bricks). Dry feed for all three can precede the first reactor.
One four-block thermal order costs 4 tungsten sheet metal and two components:
8 tungsten at the blueprint table, 12 by hand. Four orders for both machines
leave one thermal block. A later 48-block ore works adds twelve more orders.
Keeping the 1 surplus still requires twelve. One press mold takes 4 HOP dust
by hand. Plate casting consumes 8 * 144 mB for the pair of rocket engines.

Costs assume externally supplied IE power, coke, dies, plates, glass and controls.
Dry W/Mo/Cr extraction trades throughput for deterministic startup. Check e.g.
16 W for two thermal orders: 32 scheelite powder by the dry arc route, versus
16 powder, 4 B HCl and 2.304 B ammonia with the closed plant below. Never credit
random products to startup. Grade separation accepts ONLY native grade items.
Broken scrap and molten alloys cannot be used as ore. SAG bonus is always off.
Large and small reactors are separate serializers. Acid returned by crystallizers
must be counted, especially for gold/platinum. No mineral waste regenerates ore.
Structure counts and serializers checked statically, not actual fluid insertion,
tag priority at reload, hardcoded recycling or machine throughput in a world.
"""
from copy import deepcopy

IG = 'immersivegeology:'
IE = 'immersiveengineering:'
CT = 'crust_to_cosmos:'


def name(value):
    if value.startswith('!'):
        return IE + value[1:]
    if value.startswith('@'):
        return 'minecraft:' + value[1:]
    if value.startswith('$'):
        return CT + value[1:]
    return value if ':' in value else IG + value


def unpack(spec):
    return spec if isinstance(spec, tuple) else (spec, 1)


def stack(spec):
    item, count = unpack(spec)
    return {'id': name(item), 'count': count}


def inp(spec):
    item, count = unpack(spec)
    pred = {'tag': item[1:]} if item.startswith('#') else {'item': name(item)}
    return pred if count == 1 else {'basePredicate': pred, 'count': count}


def liquid(spec):
    if not spec:
        return {}
    item, amount = spec
    return {'id': name(item), 'amount': amount}


def reagent(spec):
    kind, amount = spec
    return {'tag': 'minecraft:water' if kind == 'water' else 'c:' + kind, 'amount': amount}


def build(jar, existing):
    out = {}

    def add(key, row):
        path = CT + 'geo/' + key
        assert path not in out and path not in jar and path not in existing, path
        out[path] = row

    def replace(path, **changes):
        key = IG + path
        assert key not in out and key not in existing and 'neoforge:conditions' not in jar[key], key
        out[key] = deepcopy(jar[key]) | changes
        return out[key]

    def arc(key, feed, additives, products, slag='!slag', ticks=300):
        assert len(additives) <= 4
        add('arc/' + key, dict(type=IE+'arc_furnace', input=inp(feed),
            additives=list(map(inp, additives)), results=list(map(stack, products)),
            slag=stack(slag), time=ticks, energy=512*ticks))

    def sag(key, feed, products, energy):
        add('mill/' + key, dict(type='enderio:sag_milling', input=inp(feed), bonus='none',
            energy=energy, outputs=[{'item': stack(x), 'chance': p} for x, p in products]))

    def wash(key, feed, main, side, chance, water=500):
        add('jig/' + key, dict(type=IG+'gravity_separator', input=inp(feed), result=stack(main),
            byproduct=stack(side), byproduct_chance=chance, time=240, water=water))

    def kiln(key, feed, product, heat, ticks=400):
        assert heat in (30, 75, 120, 165)
        add('kiln/' + key, dict(type=IG+'rotary_kiln', input=inp(feed),
            result=stack(product), heat=heat, time=ticks))

    def mix(key, feed, solvent, product):
        assert solvent[1] == product[1]
        add('mixer/' + key, dict(type=IE+'mixer', fluid=reagent(solvent),
            inputs=list(map(inp, feed)), result=liquid(product), energy=6400))

    def react(key, feed, fluids, product, liquor=None, small=False, ticks=300):
        assert 1 <= len(fluids) <= (2 if small else 3)
        row = dict(type=IG+('small_' if small else '')+'chemical_reactor', itemInput=inp(feed),
                   result=stack(product) if product else [], fluidResult=liquid(liquor),
                   time=ticks, energy=ticks * (128 if small else 256))
        if small:
            row['damage_per_second'] = 0
        for suffix, fluid in zip('ABC', fluids):
            row['fluidInput'+suffix] = reagent(fluid)
        add('digestion/' + key, row)

    def spin(key, feed, product, primary, secondary=None):
        add('clarifier/' + key, dict(type=IG+'centrifuge', fluid_input=reagent(feed),
            item_output=stack(product), primary_fluid_out=liquid(primary),
            secondary_fluid_out=liquid(secondary), energy=307200, time=600))

    def precision(key, feed, fluid, products, ticks=160):
        add('assembly/' + key, dict(type=CT+'precision_assembly', blueprint='components',
            inputs=list(map(inp, feed)), fluid_input={'fluid': name(fluid[0]), 'amount': fluid[1]},
            outputs=list(map(stack, products)), energy=ticks*320, time=ticks))

    def shape(path, result, pattern, **symbols):
        row = dict(type='minecraft:crafting_shaped', category='misc', pattern=pattern.split('/'),
                   key={k: inp(v) for k, v in symbols.items()}, result=stack(result))
        if path.startswith('crafting/'):
            replace(path, **row)
        else:
            add('tools/' + path, row)

    # Edge material can go straight to a wet jig. At 1 clean vs IE's expected
    # 1.33 it deliberately trades metal for less equipment. For rich pieces a
    # sealed SAG mill delivers 1 clean + 0.40 expected dirty plus a trace associate,
    # rather than IE's expected 1.66 dirty. The last pair is a mineral-specific
    # fine fraction released ONLY by crushing clean ore rather than ball milling.
    # Avoid giving e.g. End cryolite, HF or a Nether sulphide from Overworld gangue.
    # ore         gangue from poor    bonus from rich                  fines from clean
    grades = {
        'acanthite':   ('@blackstone', .50, 'metal_oxide_lead', .12, '!dust_sulfur', .30),
        'alumina':     ('@clay_ball', .65, 'powder_cryolite', .15, 'metal_oxide_silicon', .25),
        'anatase':     ('@end_stone', .60, 'metal_oxide_iron', .45, 'powder_zircon', .10),
        'apatite':     ('@calcite', .20, '!fertilizer', .75, '@bone_meal', .45),
        'bauxite':     ('@clay_ball', .75, 'metal_oxide_iron', .30, 'metal_oxide_silicon', .30),
        'cassiterite': ('@sand', .65, 'metal_oxide_tungsten', .08, 'metal_oxide_iron', .18),
        'chalcocite':  ('@basalt', .60, 'metal_oxide_nickel', .12, '!dust_sulfur', .35),
        'chalcopyrite':('@blackstone', .60, 'metal_oxide_iron', .25, None, 0),
        'chromite':    ('@gravel', .80, 'metal_oxide_iron', .35, 'metal_oxide_magnesium', .10),
        'cobaltite':   ('@netherrack', .70, 'metal_oxide_nickel', .10, None, 0),
        'copper':      ('@granite', .70, '!nugget_silver', .08, None, 0),
        'cryolite':    ('@end_stone', .65, 'compound_dust_sodium', .40, 'powder_fluorite', .12),
        'cuprite':     ('@red_sand', .40, 'metal_oxide_manganese', .12, '@clay_ball', .25),
        'fluorite':    ('@calcite', .22, 'compound_dust_calcium', .75, '@sand', .40),
        'galena':      ('@gravel', .70, '!nugget_silver', .30, '!dust_sulfur', .25),
        'gold':        ('@red_sand', .55, '!nugget_copper', .50, None, 0),
        'gypsum':      ('@clay_ball', .60, 'compound_dust_calcium', .50, None, 0),
        'hematite':    ('@red_sand', .60, 'metal_oxide_chromium', .075, '@red_dye', .35),
        'ilmenite':    ('@sand', .70, 'metal_oxide_iron', .40, None, 0),
        'lead':        ('@gravel', .75, '!nugget_copper', .25, None, 0),
        'magnetite':   ('@cobbled_deepslate', .75, 'metal_oxide_nickel', .075, 'metal_oxide_manganese', .05),
        'millerite':   ('@flint', .40, 'metal_oxide_chromium', .08, '!dust_sulfur', .20),
        'molybdenite': ('@basalt', .75, '!dust_sulfur', .75, None, 0),
        'monazite':    ('@sand', .80, 'powder_apatite', .35, 'powder_zircon', .10),
        'platinum':    ('@flint', .35, '!nugget_nickel', .50, None, 0),
        'pyrite':      ('@blackstone', .75, '!dust_sulfur', .90, 'metal_oxide_molybdenum', .04),
        'pyrolusite':  ('@gravel', .85, 'metal_oxide_iron', .30, '@black_dye', .25),
        'scheelite':   ('@calcite', .25, 'compound_dust_calcium', .80, 'compound_dust_calcium', .22),
        'silver':      ('@sand', .55, '!nugget_lead', .60, None, 0),
        'smithsonite': ('@calcite', .30, 'metal_oxide_copper', .12, 'compound_dust_calcium', .40),
        'sphalerite':  ('@flint', .25, '!dust_sulfur', .65, 'metal_oxide_iron', .15),
        'uraninite':   ('@cobbled_deepslate', .65, 'metal_oxide_lead', .18, '@gravel', .50),
        'vanadinite':  ('@red_sand', .50, '!nugget_lead', .70, 'compound_dust_calcium', .12),
        'wolframite':  ('@granite', .75, 'metal_oxide_manganese', .30, 'metal_oxide_iron', .35),
        'zircon':      ('@sand', .85, 'metal_oxide_silicon', .60, 'powder_apatite', .08),
    }
    for ore, (gangue, p, associate, q, fines, r) in grades.items():
        clean = 'crushed_ore_' + ore
        wash(ore, 'poor_ore_' + ore, clean, gangue, p)
        sag('rich_' + ore, 'rich_ore_' + ore, [(clean, 1), ('dirty_' + clean, .40), (associate, q)], 9600)
        if fines:
            key, = [k for k in jar if k.startswith(IG+'crushing/crush_crushed_ore_'+ore+'_to_')
                    and k.endswith('grit')]
            replace(key[len(IG):], secondaries=[{'chance': r, 'output': inp(fines)}])

    # Eleven original IDs duplicate crusher inputs in b5526. Reuse those
    # serializers for a dry pre-grind or for washed crystalline feed. Dirty
    # native copper must not skip the washed input for insulating glass.
    for key in jar:
        if not key.startswith(IG+'crushing/crush_crushed_ore'):
            continue
        path = key[len(IG):]
        if key.endswith('grit2'):
            ore = jar[key]['input']['item'].removeprefix(IG+'crushed_ore_')
            if ore == 'copper':
                replace(path, input=inp('crystal_carnallite'), result=stack('grit_carnallite'))
            else:
                replace(path, input=inp('dirty_crushed_ore_'+ore), energy=12000)
        elif key.endswith('alumina_to_dust'):
            replace(path, input=inp('crystal_rocksalt'), result=stack('grit_rocksalt'))
        elif key.endswith('apatite_to_dust'):
            replace(path, input=inp('crystal_saltpeter'), result=stack('grit_saltpeter'))

    # The chemical mill yields no bonus. Ender IO captures dust at an energy
    # premium after the reverberatory furnace or kiln, not from smelted metal.
    for ore, side, chance in [
        ('acanthite','!dust_sulfur',.26), ('chalcocite','!dust_sulfur',.34),
        ('chalcopyrite','!dust_sulfur',.48), ('cobaltite','!dust_sulfur',.22),
        ('galena','!dust_sulfur',.32), ('millerite','!dust_sulfur',.28),
        ('molybdenite','!dust_sulfur',.50), ('pyrite','!dust_sulfur',.65),
        ('sphalerite','!dust_sulfur',.25), ('ilmenite','metal_oxide_silicon',.25),
        ('smithsonite','compound_dust_calcium',.28), ('vanadinite','@sand',.65)
    ]:
        sag('calcine_'+ore, 'slag_'+ore, [('powdered_slag_'+ore, 1), (side, chance)], 19200)

    # Pellet handling earns usable nonmetal residues instead of generic slag.
    # The metavanadate slag is itself ore. Do not replace either output.
    for ore, tail in {
        'acanthite':'!dust_sulfur', 'cassiterite':'@glass', 'chalcocite':'!dust_sulfur',
        'cuprite':'@brick', 'galena':'!dust_sulfur', 'hematite':'!slag_gravel',
        'magnetite':'!slag_glass', 'millerite':'!dust_sulfur', 'pyrite':('!dust_sulfur',2),
        'pyrolusite':'@black_dye', 'smithsonite':'compound_dust_calcium',
        'sphalerite':'!dust_sulfur',
    }.items():
        replace('blasting/blast_pellet_'+ore+'_to_ingot', slag=stack(tail))

    # A reliable first oxide supply before Hastelloy, caustic, rotary or bulk
    # equipment exists. All four concentrates come from the IG ball mill.
    coke = '!dust_coke'
    arc('scheelite', ('powder_scheelite',2), [coke,'@sand'], ['metal_oxide_tungsten'], 'compound_dust_calcium')
    arc('wolframite', ('powder_wolframite',3), [(coke,2),'@calcite'], ['metal_oxide_tungsten','compound_dust_manganese'])
    arc('molybdenite', ('powdered_slag_molybdenite',2), [coke,'@calcite'], ['metal_oxide_molybdenum'], '!dust_sulfur')
    arc('chromite_roast', ('grit_chromite',2), [('@calcite',2),coke], ['metal_oxide_chromium','metal_oxide_iron'])
    arc('magnesia', ('sediment_carnallite',4), ['@calcite',coke], ['metal_oxide_magnesium'], '@sand')
    arc('zircon_sinter', ('powder_zircon',3), [('@calcite',2),coke], ['compound_dust_zirconium'], 'metal_oxide_silicon')
    arc('red_mud', ('powder_bauxite',3), [('!dust_coke',2),'@calcite'], [('compound_dust_aluminum',2)], 'metal_oxide_iron')
    # A red mud alternative when the blast furnace has not yet been built.
    wash('grit_bauxite', 'grit_bauxite', 'compound_dust_aluminum', 'metal_oxide_iron', .12, 1000)
    wash('magnesium', 'grit_carnallite', 'compound_dust_magnesium', '@sand', .20)
    wash('soda', 'grit_rocksalt', 'compound_dust_sodium', '@clay_ball', .15)
    wash('nitrate', 'grit_saltpeter', '!dust_saltpeter', '@sand', .40)
    kiln('magnesia','compound_dust_magnesium','metal_oxide_magnesium',120)
    kiln('manganese','compound_dust_manganese','metal_oxide_manganese',120)
    kiln('zinc','compound_dust_zinc','metal_oxide_zinc',75)
    kiln('vanadium','compound_dust_vanadium','metal_oxide_vanadium',165)
    kiln('silver','compound_dust_silver','metal_oxide_silver',120)
    kiln('thorium','compound_dust_thorium','metal_oxide_thorium',165)
    kiln('alumina','powder_alumina','metal_oxide_aluminum',75)
    kiln('soda_ash','sediment_rocksalt','compound_dust_sodium',120)
    kiln('brucite','sediment_carnallite','compound_dust_magnesium',120)
    kiln('nitre','sediment_saltpeter','!dust_saltpeter',75)
    kiln('chromium','compound_dust_chromium','metal_oxide_chromium',165)
    kiln('silica','@quartz','metal_oxide_silicon',120)
    kiln('copper','compound_dust_copper','metal_oxide_copper',120)

    # A separate use for each oxide: trade the pelletizer for coke and flux
    # or substitute a specific concentrate during alloy production. Never
    # process the same ingot, pure dust or recoverable part as a second ore.
    arc('tin_bronze', ('oxide_pellet_copper',3), ['oxide_pellet_tin',coke], [('ingot_bronze',4)])
    arc('native_bronze', ('pellet_cuprite',3), ['pellet_cassiterite',coke,'metal_oxide_calcium'], [('ingot_bronze',4)])
    arc('constantan', ('pellet_chalcocite',2), [('pellet_millerite',2),coke,'metal_oxide_calcium'], [('!ingot_constantan',4)],'!dust_sulfur')
    arc('oxide_constantan','oxide_pellet_nickel',['oxide_pellet_copper',coke],[('!ingot_constantan',2)])
    arc('electrum','pellet_acanthite',['@gold_ingot',coke,'metal_oxide_calcium'],[('!ingot_electrum',2)],'!dust_sulfur')
    arc('silver','metal_oxide_silver',[coke],['!ingot_silver'])
    arc('zinc','metal_oxide_zinc',[coke,'metal_oxide_calcium'],['ingot_zinc'])
    arc('zirconium',('metal_oxide_zirconium',2),[('grit_magnesium',2),coke],['ingot_zirconium'],'metal_oxide_magnesium')
    arc('ferrochrome', ('oxide_pellet_chromium',2), [('oxide_pellet_iron',6),(coke,2),'metal_oxide_calcium'], [('ingot_stainless_steel',8)])
    arc('stainless', ('pellet_hematite',6), [('ingot_chromium',2),(coke,2),'metal_oxide_calcium'], [('ingot_stainless_steel',8)])
    arc('carbide', ('oxide_pellet_tungsten',2), [('!dust_hop_graphite',2),coke], [('ingot_tungsten_carbide',2)])
    arc('alloy_bath', ('pellet_millerite',8), [('ingot_chromium',4),('ingot_molybdenum',2),'@iron_ingot','ingot_tungsten'], [('ingot_hastelloy',12)], ('!dust_sulfur',2), 1800)
    arc('tool_steel', ('!ingot_steel',12), ['oxide_pellet_manganese','oxide_pellet_tungsten','oxide_pellet_molybdenum','ingot_vanadium'], [('ingot_high_speed_steel',16)], ('!slag',3), 1800)
    arc('cobalt', ('metal_oxide_cobalt',2), [coke,'metal_oxide_calcium'], [('ingot_cobalt',2)])
    arc('moly_crystal','crystal_molybdenum',[coke],['ingot_molybdenum'])
    arc('zinc_crystal','crystal_zinc',[coke],['ingot_zinc'])
    arc('vanadium_crystal','crystal_vanadium',['grit_magnesium'],['ingot_vanadium'],'metal_oxide_magnesium')
    arc('neodymium','metal_oxide_neodymium',[('grit_magnesium',2),'powder_fluorite'],['ingot_neodymium'],'metal_oxide_magnesium')
    arc('aluminium',('compound_dust_aluminum',4),[(coke,3),'powder_cryolite'],[('!ingot_aluminum',3)])

    # Salts can go to a crystal grind, or be washed clean in a centrifuge.
    # Keep the cheap 64 mB mixer route viable. Prepared liquor avoids off-size
    # batch residues but uses an extra mill and 2 feeds. Brine is NOT acid.
    for salt, binder in [('rocksalt','@sand'), ('saltpeter','@clay_ball'), ('carnallite','@calcite')]:
        # IG b5526 MaterialSaltpeter delegates POWDER to IE despite the IG item model.
        powder = '!dust_saltpeter' if salt == 'saltpeter' else 'powder_' + salt
        add('salt/'+salt, dict(type=IG+'ballmill', input=inp('grit_'+salt),
            result=inp(powder), energy=32000, time=400))
        mix('brine_'+salt, [(powder,2),binder], ('water',250), ('slurry_brine_'+salt,250))
        # Changing the solid outlet differentiates sediment filtration from
        # the clean mixer while measuring 1 B of feed into seven acid charges.
        suffix = 'magnesium' if salt == 'carnallite' else 'sodium'
        residue = dict(rocksalt='compound_dust_sodium', saltpeter='!dust_saltpeter',
                       carnallite='compound_dust_magnesium')[salt]
        replace('centrifuge/spin_cloudy_brine_'+salt+'_to_'+suffix+'_centrifuge',
                item_output=stack(residue), primary_fluid_out=liquid(('slurry_brine_'+salt,875)),
                secondary_fluid_out=liquid(('@water',125)))

    # Reagents for independent startup, buffer make-up and waste treatment.
    # Retain IE's lead and vanadium refinery catalyst routes for flue gas.
    mix('spent_lime', ['!slag_gravel','@clay_ball',coke], ('water',750), ('fluid_binding_agent',750))
    mix('bone_binder', ['@bone_meal','@slime_ball','!dust_wood'], ('water',1000), ('fluid_binding_agent',1000))
    mix('soda', [('compound_dust_sodium',2),'metal_oxide_calcium'], ('water',250), ('fluid_sodium_hydroxide',250))
    mix('sulfur', [('!dust_sulfur',2),'!dust_saltpeter'], ('water',250), ('fluid_sulfuric_acid',250))
    mix('ammonia', [('!fertilizer',2),'metal_oxide_calcium'], ('water',250), ('fluid_ammonia_solution',250))
    mix('acid_brine', [('powder_rocksalt',2)], ('sulfuric_acid',125), ('fluid_hydrochloric_acid',125))
    mix('acid_nitre', [('!dust_saltpeter',2)], ('sulfuric_acid',125), ('fluid_nitric_acid',125))
    mix('acid_fluorite', [('powder_fluorite',2)], ('sulfuric_acid',125), ('fluid_hydrofluoric_acid',125))
    mix('lye', ['grit_rocksalt', 'compound_dust_calcium'], ('water',125), ('fluid_sodium_hydroxide',125))
    mix('phosphate', [('powder_apatite',2)], ('sulfuric_acid',125), ('fluid_phosphoric_acid',125))
    add('acid/aqua_regia',dict(type=IE+'refinery', input0=reagent(('hydrochloric_acid',375)),
        input1=reagent(('nitric_acid',125)), catalyst=inp('plate_hastelloy'),
        result=liquid(('fluid_aqua_regia',500)), energy=3200))
    react('nitrogen', ('!dust_saltpeter',2), [('sulfuric_acid',250)],
          'compound_dust_sodium', ('fluid_nitric_acid',250), small=True)
    react('sulfur', ('!dust_sulfur',2), [('water',500),('nitric_acid',125)],
          None, ('fluid_sulfuric_acid',500), small=True)
    react('lime_scrubber', 'metal_oxide_calcium', [('sulfur_dioxide',500),('water',250)],
          'compound_dust_calcium', ('fluid_sulfuric_acid',125))
    react('scrub_fluoride', 'metal_oxide_calcium', [('hydrofluoric_acid',250)],
          'powder_fluorite', ('@water',125), small=True)
    react('fertilizer', 'powder_apatite', [('ammonia_solution',250),('phosphoric_acid',125)],
          ('!fertilizer',4), ('fluid_chemical_waste',125))
    react('silicate', ('@sand',4), [('sodium_hydroxide',250)],
          ('metal_oxide_silicon',2), ('cloudy_slurry_chemical_waste_sodium',60))
    react('sealant', ('metal_oxide_silicon',2), [('phenolic_resin',250),('binding_agent',250)],
          None, ('fluid_ehv_insulation',250))
    react('spent_alkali', 'metal_oxide_calcium', [('chemical_waste',500)],
          '!slag_gravel', ('@water',375), small=True)
    react('filter_mud', '!dust_wood', [('cloudy_chemical_waste_bauxite',240)],
          'metal_oxide_iron', ('fluid_chemical_waste',144), small=True)
    react('tailings', 'compound_dust_calcium', [('cloudy_chemical_waste_molybdenite',480)],
          '!dust_sulfur', ('fluid_ammonia_solution',120))
    react('phosphate_return', 'metal_oxide_magnesium', [('clean_chemical_waste_monazite',432)],
          'compound_dust_magnesium', ('fluid_phosphoric_acid',125))
    react('spent_nitrate', ('@charcoal',2), [('cloudy_chemical_waste_uraninite',480)],
          '!slag', ('fluid_nitric_acid',100))
    spin('liquor', ('chemical_waste',1000), '!slag_gravel', ('@water',500), ('fluid_binding_agent',125))
    spin('bayer', ('cloudy_chemical_waste_bauxite',480), 'metal_oxide_iron',
         ('fluid_sodium_hydroxide',125), ('fluid_chemical_waste',250))
    spin('ammonia', ('cloudy_chemical_waste_molybdenite',360), '!slag',
         ('fluid_ammonia_solution',150), ('fluid_chemical_waste',125))
    spin('nitrate', ('cloudy_chemical_waste_uraninite',600), '!slag',
         ('fluid_nitric_acid',125), ('fluid_chemical_waste',375))
    spin('caustic', ('cloudy_chemical_waste_sodium',240), 'compound_dust_sodium',
         ('fluid_sodium_hydroxide',125), ('@water',100))
    spin('monazite', ('clean_chemical_waste_monazite',648), 'compound_dust_calcium',
         ('fluid_sodium_hydroxide',125), ('fluid_chemical_waste',375))

    # At 144 mB per crystal, b5526's 432 mB from one native precious ore
    # otherwise yields 3 ingots before the osmium residue. Platinum residues
    # themselves give platinum on ammoniation, so charge 3 ore for 2 + 1.
    # Keep the direct mixed acid and premixed aqua regia inputs distinct.
    for scale in ('small_chemical_reactor/', 'chemical_reactor/'):
        big = scale == 'chemical_reactor/'

        def leach(key, amount, feed=None, solid=None, **changes):
            path = scale+'leach_'+key
            template = jar[IG+path]
            if feed is not None:
                changes['itemInput'] = inp(feed)
            if solid:
                changes['result'] = stack(solid)
            changes['fluidResult'] = template['fluidResult'] | {'amount': amount}
            return replace(path, **changes)

        for metal in ('gold','platinum'):
            for variant in ('','2'):
                charge = 3 if metal == 'platinum' else (2 if big else 1)
                volume = 288 if metal == 'platinum' else charge*144
                leach('crushed_ore_'+metal+'_to_slurry'+variant, volume,
                      ('crushed_ore_'+metal, charge),
                      None if metal == 'platinum' else ('!slag_gravel' if big else '@sand'))
        leach('crushed_ore_silver_to_slurry', 144, solid='!nugget_lead' if big else '@sand')
        leach('crushed_ore_copper_to_slurry', 144, solid='metal_oxide_iron' if big else '@gravel')
        leach('scheeliteore_to_slurry', 144, solid='compound_dust_calcium' if big else '@sand')
        leach('wolframiteore_to_slurry', 288, ('powder_wolframite',2),
              ('compound_dust_manganese',2) if big else 'compound_dust_manganese')
        leach('chromium_oxide_to_slurry', 144, fluidInputB=reagent(('water',125 if big else 250)))
        leach('molybdeniteore_to_slurry', 432, ('powdered_slag_molybdenite',3),
              fluidInputA=reagent(('ammonia_solution',600 if big else 750)))
        leach('ore_powder_zircon_to_slurry',144,solid='metal_oxide_silicon' if big else '@sand')
        leach('ore_powder_bauxite_to_slurry',144,solid='@clay_ball' if big else '@gravel')
        leach('thorium_metal_oxide_to_slurry',144,solid='compound_dust_calcium' if big else '!slag')
        leach('neodymium_metal_oxide_to_slurry',144,solid='compound_dust_calcium' if big else '!slag')
        leach('zinc_oxide_to_slurry',144,solid='!slag_gravel' if big else '@sand')
        # Avoid using the same residue as two deposits. Both sizes recover
        # osmium for the post-flight contacts. Scale saves fresh reagent.
        for ore, volume in {'pyrite':288,'millerite':288,'acanthite':288,
                            'galena':288,'chalcocite':144,'cobaltite':288}.items():
            leach('powdered_slag_'+ore+'_to_slurry',volume,
                  solid='compound_dust_osmium',
                  fluidInputA=jar[IG+scale+'leach_powdered_slag_'+ore+'_to_slurry']['fluidInputA']
                              | {'amount': 500 if big else 625})

    # Convert just one 144 mB batch of the five mixed sulfide mother liquors
    # per crystal. The feed was already charged for the first crystal above.
    for ore, metal in [('acanthite','lead'), ('chalcocite','nickel'), ('galena','silver'),
                       ('millerite','chromium'), ('pyrite','molybdenum')]:
        path = 'crystallizer/crystallize_mineral_slurry_'+ore+'_to_'+metal+'_crystal'
        replace(path, fluidResult=jar[IG+path]['fluidResult'] | {'amount':144})

    # The stock uraninite chain supplied 648/216 * 648/144 = 13.5 compounds
    # and thorium mother liquor per powder. One run now yields one of each.
    replace('chemical_reactor/leach_uraniniteore_to_slurry',
            fluidResult=liquid(('cloudy_slurry_phosphoric_acid_uraninite',216)),
            result=stack('!slag'))
    replace('chemical_reactor/leach_uraniniteore_to_slurry2',
            fluidResult=liquid(('cloudy_slurry_nitric_acid_uraninite',144)),
            result=stack('compound_dust_calcium'))

    # Diversion before ordinary concentration. Each feed is spent once,
    # including the lead already taken from roasted vanadinite.
    react('argentite', ('grit_acanthite',2), [('nitric_acid',250)],
          'compound_dust_silver', ('fluid_chemical_waste',125), small=True)
    react('zinc_carbonate', 'grit_smithsonite', [('phosphoric_acid',125)],
          'compound_dust_zinc', ('fluid_chemical_waste',64), small=True)
    react('zinc_sulfide', ('powder_sphalerite',2), [('nitric_acid',250),('water',125)],
          ('compound_dust_zinc',2), ('fluid_sulfur_dioxide',50))
    react('vanadate', 'powdered_slag_vanadinite', [('sodium_hydroxide',250)],
          'compound_dust_vanadium', ('cloudy_slurry_chemical_waste_sodium',60), small=True)
    react('vanadium_sulfate', 'metal_oxide_vanadium', [('sulfuric_acid',250)],
          None, ('slurry_sulfuric_acid_vanadinite',144))
    add('crystal/vanadium', dict(type=IG+'crystallizer', input=reagent(('clean_sulfuric_acid_vanadinite',144)),
        result=stack('crystal_vanadium'), fluidResult=liquid(('fluid_sulfuric_acid',120)),
        time=450,energy=57600))
    react('thorite', 'grit_thorite', [('sodium_hydroxide',250),('water',125)],
          'compound_dust_thorium', ('cloudy_slurry_chemical_waste_sodium',60))
    react('thorianite', 'grit_thorianite', [('nitric_acid',250)], None,
          ('slurry_nitric_acid_thorium',144), small=True)
    react('salt_pan', 'sediment_carnallite', [('water',125),('hydrochloric_acid',250)],
          '@sand', ('slurry_hydrochloric_acid_magnesium',125))
    react('sulfuric_nickel', ('grit_millerite',2), [('sulfuric_acid',375)],
          '!dust_sulfur', ('slurry_sulfuric_acid_nickel',288))
    react('hydrochloric_nickel', 'metal_oxide_nickel', [('hydrochloric_acid',250)],
          None, ('slurry_hydrochloric_acid_nickel',144), small=True)
    react('lead', 'metal_oxide_lead', [('hydrochloric_acid',250)],
          None, ('slurry_hydrochloric_acid_lead',144), small=True)
    react('brass_residue', ('powdered_slag_chalcopyrite',2), [('hydrochloric_acid',500)],
          'metal_oxide_iron', ('slurry_hydrochloric_acid_copper',288))
    react('titanium', ('powdered_slag_ilmenite',2), [('hydrochloric_acid',750),('water',250)],
          ('metal_oxide_iron',2), ('slurry_hydrochloric_acid_titanium',216))
    react('acid_iron', ('grit_magnetite',3), [('sulfuric_acid',750)],
          'metal_oxide_iron', ('slurry_sulfuric_acid_iron',288))
    react('cobalt', ('slag_cobaltite',2), [('nitric_acid',375)],
          '!dust_sulfur', ('slurry_nitric_acid_cobalt',144), small=True)

    # Machine customers. Preserve both the 2-plate blueprint and the manual
    # 4-plate first tungsten component. The two structural assemblies have
    # different binders and fabrication costs. No cast-only metal is required.
    resin = ('!phenolic_resin',250)
    binder = ('fluid_binding_agent',500)
    precision('thermal_joint', [('plate_tungsten',6),('rod_molybdenum',2),
              ('@copper_ingot',4),('!wire_copper',4)], resin, [('mechanical_component_tungsten',4)])
    precision('acid_joint', [('plate_hastelloy',6),('rod_chromium',2),
              ('!ingot_electrum',4),('$pressure_seal',1)], ('fluid_ehv_insulation',250),
              [('mechanical_component_hastelloy',4)])
    precision('jacket', [('storage_block_refractory_brick',6),('plate_bronze',4),('!wire_steel',2)],
              binder, [('storage_block_reinforced_refractory_brick',6)])
    precision('lining', [('metal_oxide_aluminum',6), ('metal_oxide_zirconium',2), ('metal_oxide_magnesium',4),
              ('refractory_brick',4),('metal_oxide_silicon',2)], ('fluid_phosphoric_acid',250),
              [('storage_block_industrial_refractory_brick',8)])
    precision('foundation', [('!plate_steel',4), ('!stick_steel',4),('!wire_steel',4),('!slag_gravel',4)],
              ('!concrete',1000), [('storage_block_srconcrete',12)])
    precision('anode_bus', ['!storage_electrum', ('wire_tungsten_carbide',4),
              ('plate_ehv_insulation',2),('!wire_electrum',2)], ('fluid_ehv_insulation',500),
              [('energy_pipe_high_voltage_cable',4)])
    precision('die_blocks', [('!dust_hop_graphite',6),('!dust_coke',2),'@clay_ball'],
              binder, [('mold_blank_graphite',2)])
    precision('sinter', [('powder_tungsten',4),('!dust_hop_graphite',3),'grit_cobalt'],
              ('fluid_binding_agent',250), [('powder_tungsten_carbide',4)])
    precision('bearing', [('rod_stainless_steel',6),('plate_stainless_steel',3),('!wire_steel',2)],
              resin, [('scaffolding_stainless_steel_standard',8)])
    precision('rails', [('rod_stainless_steel',4),('plate_stainless_steel',4),('!stick_steel',2)],
              resin, [('fence_stainless_steel',4)])
    precision('rotor_vanes', [('ingot_tungsten',6),('rod_molybdenum',4),('!plate_steel',2)],
              ('fluid_binding_agent',500), [('sheetmetal_block_tungsten',8)])

    # A first tool can be assembled without the precision line. Keep the
    # pre-existing four ingots and block on all drill heads. No salvaging
    # damaged tools, blueprints, molds or machine inventories as raw materials.
    shape('crafting/drill_head_high_speed_steel', 'drill_head_high_speed_steel',
          ' VI/CII/BIH', V='plate_vanadium', C='plate_cobalt',
          I='ingot_high_speed_steel', B='storage_block_high_speed_steel', H='!component_steel')
    shape('crafting/drill_head_titanium','drill_head_titanium',' WI/PII/BIS',
          W='wire_titanium', P='plate_titanium', I='ingot_titanium',
          B='storage_block_titanium', S='$pressure_seal')
    shape('crafting/drill_head_tungsten_carbide','drill_head_tungsten_carbide',' DI/PII/BIR',
          D='@diamond', P='plate_tungsten_carbide', I='ingot_tungsten_carbide',
          B='storage_block_tungsten_carbide', R='rod_tungsten_carbide')
    shape('crafting/craft_metal_detector','metal_detector','NNN/SCS/BRB', N='plate_neodymium',
          S='ingot_silicon', C='!coil_lv', B='!plate_steel', R='$sealed_circuit')
    shape('crafting/craft_hastelloy_component','mechanical_component_hastelloy','PP / IS/ PP',
          P='plate_hastelloy', I='!ingot_electrum', S='!wire_electrum')

    return out

