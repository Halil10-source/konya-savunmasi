"""Ses efektlerinin künyesi: ad -> (çeşit sayısı, süre sn, tanıyıcıdan beklenen etiketler, tarif[ler]).
Tarifler ElevenLabs ses efekti üretimine gider (tools/gen_sfx_real.py --fetch). Birden çok tarif varsa okumalar sırayla paylaşır.
LOOP: dikişsiz döngüler. Silahların tek atışları gerçek kayıttan kurulur (tools/gen_guns_real.py); buradakiler onların gövde katmanıdır."""

REC = "realistic field recording, high fidelity, no music"
FOL = "realistic foley recording, close, dry, high fidelity, no music"
GUN = ["Gunshot", "Machine gun", "Artillery", "Fusillade", "Explosion", "Boom"]
ZOM = ["Growling", "Groan", "Roar", "Grunt", "Screaming", "Breathing", "Gasp", "Snarl", "Wheeze", "Snoring", "Burping", "Howl", "Moan", "Yell", "Shout", "Whimper"]
MET = ["Clang", "Metal", "Bang", "Ding", "Smash", "Clatter", "Clink", "Chink", "Tools", "Hammer", "Jingle", "Rattle", "Slam", "Gong", "Bell", "Chain"]
WOOD = ["Wood", "Crack", "Knock", "Splinter", "Smash", "Thump", "Bang", "Chop", "Crushing", "Breaking", "Tap", "Clatter"]
ONE = {
	# --- silahların gövde katmanı
	"rifle": (4, 2.0, GUN, ["One single gunshot from a 7.62 battle rifle fired outdoors in a city street, very close perspective, sharp supersonic crack, deep powerful punch, short echo off buildings, " + REC]),
	"rifle2": (4, 1.6, GUN, ["Single loud 5.56 assault rifle gunshot, outdoors, close, sharp crack with punchy body, short echo, " + REC]),
	"smg": (6, 1.0, GUN, ["Single loud MP5 submachine gun gunshot, outdoors, close, punchy, short echo, " + REC, "One loud pistol caliber gunshot, 9mm, outdoors, close, crisp, " + REC]),
	"mg": (5, 1.2, GUN, ["One single shot from a heavy .50 caliber belt-fed machine gun, very close, thunderous deep chest-hitting boom, metallic action, short tail, " + REC]),
	"shotgun": (4, 2.2, GUN, ["One single 12 gauge pump-action shotgun blast outdoors, very close, massive wide boom, deep low end, echo rolling off buildings, " + REC]),
	"sniper": (3, 3.2, GUN, ["One single shot from a heavy .338 bolt-action sniper rifle outdoors, very close, enormous sharp crack and deep boom, long rolling echo through an empty city, " + REC]),
	"thump": (3, 1.5, GUN, ["M79 40mm grenade launcher shot, single hollow bloop thump, low punchy, outdoors, " + REC, "Grenade launcher fired once, deep muffled cannon thoomp from a wide barrel, close, " + REC]),
	"mortar": (3, 2.8, GUN, ["Mortar cannon firing once, very loud deep booming blast from the tube, artillery launch, outdoors, close, echo, " + REC, "Artillery mortar launch, single heavy low boom with metallic tube ring, military, outdoors, " + REC]),
	"flame": (4, 1.6, ["Fire", "Hiss", "Spray", "Whoosh", "Steam", "Jet", "White noise"], ["Flamethrower spraying a continuous jet of burning fuel, roaring whoosh of flames, close, " + REC]),
	# --- patlamalar
	"explosion": (3, 3.6, GUN, ["Large military explosion, close, violent blast with deep sub bass, debris raining down afterwards on the street, " + REC]),
	"explosion_small": (4, 2.6, GUN, ["Hand grenade explosion, close, short violent crack and thud, dirt and gravel falling, " + REC]),
	"bloat": (3, 1.6, ["Splash", "Squish", "Explosion", "Burst", "Splatter", "Crushing", "Smash"], ["Bloated corpse bursting open, wet meaty explosion, guts splattering on asphalt, " + FOL]),
	"whistle": (2, 1.2, ["Whistle", "Whoosh", "Missile", "Arrow", "Jet", "Fixed-wing", "Wind"], ["Incoming mortar shell falling whistle, descending pitch, fast, no explosion, " + REC]),
	"throw": (2, 0.6, ["Whoosh", "Swoosh", "Rustle", "Arrow"], ["Quick arm throw, cloth rustle and air whoosh of a thrown grenade, " + FOL]),
	"thunder": (3, 6.0, ["Thunder"], ["Single loud thunder crack followed by long rolling rumble, close storm, no rain, " + REC]),
	# --- mermi ve darbe
	"casing": (6, 1.4, MET, ["Single brass rifle cartridge casing falling and bouncing on asphalt, tinkling, " + FOL]),
	"shell": (3, 1.0, ["Tap", "Bouncing", "Clatter", "Click", "Tick", "Knock", "Clink"], ["Single empty plastic shotgun shell dropping and rolling on concrete, " + FOL]),
	"ricochet": (5, 1.2, ["Ricochet", "Whoosh", "Ping", "Arrow", "Gunshot", "Zing", "Whip", "Ding"], ["Single bullet ricochet off stone, sharp impact and whining zing flying away, " + REC]),
	"impact_dirt": (4, 0.7, ["Thump", "Thud", "Gunshot", "Slap", "Crushing", "Dirt"], ["Bullet hitting dirt and gravel ground, short sharp thud with small debris spray, " + FOL]),
	"armor": (3, 0.9, MET + ["Ping"], ["Bullet hitting a thick steel plate, sharp loud metallic ping, " + FOL]),
	"hit_flesh": (5, 0.6, ["Slap", "Squish", "Thump", "Thud", "Splash", "Whack", "Crushing"], ["Bullet hitting a body, wet meaty impact thud, short, " + FOL]),
	"headshot": (4, 0.9, ["Crack", "Squish", "Splash", "Crushing", "Breaking", "Smash"], ["Bullet cracking a skull, sharp bone crack and wet splatter, short, " + FOL]),
	"dismember": (3, 1.2, ["Crack", "Squish", "Crushing", "Tearing", "Splash", "Crunch"], ["Limb torn off a body, bone snapping and wet flesh ripping, gore, " + FOL]),
	"splat": (3, 0.9, ["Splash", "Squish", "Slap", "Splatter", "Thump"], ["Chunk of wet meat slapping down on asphalt, " + FOL]),
	# --- sipere vuruş: malzemesine göre
	"impact_tahta": (4, 0.9, WOOD, ["Heavy fist slamming into a wooden plank barricade, boards creak and splinter, single hit, " + FOL]),
	"impact_hurda": (4, 1.0, MET, ["Heavy body slamming into a barricade of scrap sheet metal and car doors, rattling dented metal, single hit, " + FOL]),
	"impact_kum": (3, 0.8, ["Thump", "Thud", "Slap", "Sand", "Whack"], ["Heavy fist punching a stack of sandbags, dull thud with sand trickling, single hit, " + FOL]),
	"impact_beton": (3, 0.8, ["Thump", "Thud", "Knock", "Crushing", "Stone", "Smash", "Whack", "Slap"], ["Heavy fist slamming a concrete barrier, stony thud with crumbling grit, single hit, " + FOL]),
	"impact_celik": (3, 1.4, MET + ["Boom"], ["Heavy blow against a huge thick steel wall plate, deep resonant metallic boom, single hit, " + FOL]),
	"bit_metal": (3, 1.0, MET, ["Small heavy iron piece falling on asphalt, clank and short roll, " + FOL]),
	"bit_tin": (3, 1.0, MET, ["Bent tin sheet falling on asphalt, thin rattling clatter, " + FOL]),
	"bit_wood": (3, 0.8, WOOD, ["Broken wooden plank falling on asphalt, hollow clack, " + FOL]),
	"bit_stone": (3, 0.8, ["Stone", "Rock", "Knock", "Tap", "Crushing", "Thump", "Gravel", "Clatter"], ["Chunk of concrete falling on asphalt and crumbling, " + FOL]),
	"bit_sand": (3, 0.9, ["Sand", "Rustle", "Pour", "Thump", "Gravel", "Thud"], ["Torn sandbag dropping, sand pouring out on the ground, " + FOL]),
	"bit_rubber": (3, 0.8, ["Bouncing", "Thump", "Thud", "Basketball"], ["Old car tyre dropping on asphalt, dull rubber thump with one bounce, " + FOL]),
	"crumble": (4, 2.2, WOOD + MET, ["Part of a junk barricade breaking off, wood cracking, scrap metal and rubble tumbling down, dirt sliding, " + REC]),
	"collapse": (2, 3.6, WOOD + MET + ["Collapse", "Explosion", "Rumble"], ["Whole barricade wall of scrap, timber and sandbags collapsing, heavy crash, long falling debris, " + REC]),
	"glass": (3, 1.6, ["Glass", "Shatter", "Smash", "Breaking"], ["Shop window shattering, shards falling on pavement, " + FOL]),
	"crate_hit": (3, 1.0, WOOD, ["Wooden crate of vegetables falling off a truck and hitting asphalt, " + FOL]),
	"gate": (2, 2.4, MET + ["Squeak", "Creak", "Door", "Sliding door"], ["Heavy rusty steel gate dragged open on small wheels, latch clank, hinge groaning, " + REC]),
	# --- zombiler
	"moan": (7, 2.4, ZOM, ["Single zombie moaning, low raspy male throat, hungry, slow, close, " + REC, "Single female zombie moaning weakly, raspy dry breath, close, " + REC]),
	"growl": (6, 1.6, ZOM, ["Single zombie growling, guttural wet throat, aggressive, close, " + REC]),
	"attack": (5, 1.0, ZOM, ["Single zombie attack snarl, short vicious guttural lunge and bite, close, " + REC]),
	"scream": (5, 1.8, ZOM, ["Infected runner screeching while sprinting, hoarse feral human scream, close, " + REC]),
	"die": (6, 1.6, ZOM, ["Zombie dying, choking gurgling last groan fading out, close, " + REC]),
	"roar": (3, 2.6, ZOM, ["Huge mutated zombie brute roaring, deep chest, furious, " + REC]),
	"roar_boss": (3, 3.8, ZOM, ["Gigantic monster roar, eight hundred kilo mutated human, terrifying deep bass roar echoing in an empty city street, " + REC]),
	"crawl": (3, 1.4, ["Rustle", "Scrape", "Walk", "Rub", "Crumpling", "Crushing", "Scratch"], ["Body dragging itself across asphalt, cloth scraping and fingernails, " + FOL]),
	"climb": (3, 1.0, ["Scrape", "Rustle", "Clatter", "Metal", "Rub", "Scratch", "Bang", "Knock"], ["Hands and boots scrambling up a metal and wood barricade, scraping, " + FOL]),
	"giant_step": (3, 1.2, ["Thump", "Thud", "Boom", "Explosion", "Rumble", "Walk", "Footsteps", "Stomp"], ["Single gigantic heavy footstep, ground shaking deep boom, rubble crunching, " + REC]),
	# --- devler
	"furnace_open": (1, 2.4, MET + ["Fire", "Door", "Creak"], ["Heavy cast iron furnace door creaking open, clang, roaring fire inside, " + REC]),
	"coal_throw": (2, 1.0, MET + ["Whoosh", "Scrape", "Shovel"], ["Shovel scooping coal and hurling it, metal scrape and heavy whoosh, " + FOL]),
	"coal_hit": (3, 1.1, ["Crushing", "Stone", "Clatter", "Sizzle", "Crackle", "Thump", "Gravel", "Smash", "Fire"], ["Burning coals smashing on asphalt, scattering stones and sizzling embers, " + FOL]),
	"steam": (3, 2.4, ["Steam", "Hiss", "Spray", "Air"], ["High pressure steam bursting from a cracked boiler, violent hiss, " + REC]),
	"chain_swing": (1, 2.2, ["Chain", "Jingle", "Whoosh", "Rattle", "Metal", "Clink"], ["Heavy iron hook on a long chain swung in circles overhead, deep whooshes and rattling links, " + REC]),
	"chain_hit": (2, 1.4, MET, ["Massive iron hook smashing into a metal and wood wall, chain rattling, " + REC]),
	"chain_pull": (3, 1.4, MET + ["Creak", "Squeak"], ["Heavy chain pulled tight, links clanking, metal straining and groaning, " + REC]),
	"chain_snap": (1, 1.8, MET + ["Whip", "Crack"], ["Heavy chain under tension snapping, loud metallic crack, links scattering on asphalt, " + REC]),
	"horn_hum": (1, 1.8, ["Hum", "Static", "Buzz", "Feedback", "Mains"], ["Old public address loudspeaker switching on, electrical hum, crackle, rising feedback squeal, " + REC]),
	"horn_scream": (2, 2.8, ["Scream", "Siren", "Feedback", "Shout", "Yell"], ["Distorted inhuman scream blasting through old tannoy horn loudspeakers, feedback, echoing in a street, " + REC]),
	"horn_break": (2, 1.4, MET + ["Static", "Buzz"], ["Loudspeaker horn smashed by a bullet, tin crunch and electric fizz, " + REC]),
	# --- araçlar
	"truck_run": (1, 4.2, ["Truck", "Engine", "Vehicle", "Car", "Accelerating"], ["Old heavy diesel truck approaching fast, engine roaring louder and louder, " + REC]),
	"truck_skid": (1, 2.6, ["Skidding", "Tire squeal", "Vehicle", "Car", "Screech"], ["Heavy truck braking hard, locked tyres skidding and screeching on asphalt, " + REC]),
	"truck_crash": (2, 4.0, ["Smash", "Crash", "Vehicle", "Bang", "Glass", "Explosion", "Breaking", "Metal"], ["Heavy truck tipping over and crashing on its side, crushing metal, breaking glass, long scraping slide on asphalt, " + REC]),
	"truck_horn": (1, 4.0, ["Horn", "Honk", "Truck", "Air horn", "Vehicle"], ["Stuck truck air horn blaring continuously then slowly dying out as air runs empty, " + REC]),
	"moto_crash": (2, 2.6, ["Smash", "Crash", "Vehicle", "Motorcycle", "Skidding", "Metal", "Bang", "Clatter"], ["Motorcycle crashing and tumbling on gravel, metal scraping, engine cutting out, " + REC]),
	# --- tren
	"horn": (3, 5.0, ["Train", "Steam whistle", "Whistle", "Horn", "Toot"], ["Steam locomotive whistle, one long powerful blast with rich chime chord, steam hiss, very close at a station, echo, " + REC]),
	"train_whistle": (2, 4.0, ["Train", "Steam whistle", "Whistle", "Horn", "Toot"], ["Distant steam locomotive whistle, two blasts across a valley at night, lonely echo, " + REC]),
	"train_depart": (2, 20.0, ["Train", "Steam", "Rail", "Railroad", "Chug", "Hiss", "Vehicle"], ["Old steam locomotive starting from a standstill at a station: loud steam release, then slow heavy exhaust chuffs, each one deep and distinct, gradually getting faster, couplings clanking, " + REC]),
	"train_brake": (2, 7.0, ["Train", "Rail", "Squeal", "Brake", "Squeak", "Hiss"], ["Steam train braking to a stop at a station, iron brakes squealing, final long steam hiss, " + REC]),
	"signal": (3, 1.6, ["Whistle", "Whistling", "Police", "Referee"], ["Metal pea whistle blown by a guard, two short sharp blasts, outdoors, echo, " + REC, "Referee pea whistle, one short and one long blast, outdoors, " + REC]),
	"wagon_creak": (3, 1.8, ["Creak", "Squeak", "Wood", "Train", "Rail", "Metal"], ["Old wooden freight wagon body creaking and coupling clanking while rolling, " + REC]),
	# --- kamp hayatı
	"camp_hammer": (4, 1.6, ["Hammer", "Clang", "Tools", "Metal", "Bang", "Tap", "Clink", "Anvil"], ["Blacksmith hammer striking hot iron, two or three measured blows with ring, in a rail yard, medium distance, " + REC]),
	"camp_weld": (3, 2.6, ["Crackle", "Sizzle", "Static", "Buzz", "Fire", "Electric", "Hiss", "Tools"], ["Arc welding, electric crackling buzz of a stick welder starting, sputtering and stopping, workshop, medium distance, " + REC]),
	"camp_wrench": (3, 1.6, ["Tools", "Ratchet", "Metal", "Clink", "Click", "Clatter", "Squeak"], ["Ratchet wrench tightening a large bolt on a machine, few clicks and a metal tap, " + REC]),
	"camp_fire": (4, 2.6, ["Fire", "Crackle"], ["Small campfire crackling, wood popping, gentle, close, " + REC]),
	"camp_saw": (2, 2.4, ["Sawing", "Saw", "Scrape", "Tools", "Wood", "Rub", "Filing"], ["Hand saw cutting a wooden beam, steady strokes, outdoors, medium distance, " + REC]),
	"camp_pots": (3, 1.8, ["Dishes", "Clatter", "Cutlery", "Clink", "Metal", "Chink", "Tools"], ["Metal ladle stirring and tapping a big soup cauldron, tin plates clinking, camp kitchen, medium distance, " + REC]),
	"camp_talk": (4, 3.0, ["Speech", "Chatter", "Conversation", "Hubbub", "Crowd", "Murmur", "Babble"], ["A few tired people talking quietly in the distance, indistinct low murmur, no understandable words, outdoors at night camp, " + REC]),
	"camp_steps": (3, 2.0, ["Walk", "Footsteps", "Crunch", "Run", "Gravel"], ["One person in boots walking on railway gravel, a few steps, medium distance, " + REC]),
	"camp_cough": (2, 1.4, ["Cough", "Throat"], ["Man coughing twice in the distance, outdoors, " + REC]),
	"camp_shovel": (2, 1.8, ["Shovel", "Scrape", "Gravel", "Crunch", "Tools", "Crushing", "Dirt"], ["Shovel scooping coal and dumping it into an iron tender, " + REC]),
	# --- arayüz ve küçük işler
	"build": (3, 1.8, ["Hammer", "Tools", "Clang", "Metal", "Wood", "Bang", "Knock", "Power tool"], ["Quick repair work: hammer driving a nail into wood twice, metal clank, " + FOL]),
	"scrap": (3, 0.9, MET, ["Handful of scrap metal parts tossed into a crate, " + FOL]),
	"radio": (3, 0.7, ["Static", "Radio", "Click", "White noise", "Buzz", "Hiss"], ["Military walkie talkie squelch, short static burst and click, " + FOL]),
	"power_down": (1, 2.6, ["Hum", "Engine", "Power", "Mechanical", "Mains", "Whir", "Fan"], ["Electric generator losing power, hum winding down, breaker thunk, lights dying, " + REC]),
	"flare": (2, 1.8, ["Fire", "Hiss", "Sizzle", "Steam", "Spray", "Fizz"], ["Road flare struck and ignited, sharp scratch and loud sizzling burn, " + FOL]),
	"flare_hiss": (2, 4.0, ["Fire", "Hiss", "Sizzle", "Steam", "Spray", "White noise"], ["Burning red signal flare lying on the ground, steady fizzing hiss with sputters, " + FOL]),
}
LOOP = {
	"train_idle": (1, 16.0, ["Steam", "Train", "Hiss", "Engine"], ["Steam locomotive standing at a station, slow rhythmic breathing of the air pump, gentle steam hiss, boiler simmering, metal ticks, close, " + REC]),
	"rail_run": (1, 20.0, ["Train", "Rail", "Railroad"], ["Riding on an old freight train at steady speed, rhythmic clickety-clack of wheels over rail joints, wagon rumble, wind, recorded on the open wagon, " + REC]),
	"loco_run": (1, 14.0, ["Train", "Steam", "Rail"], ["Steam locomotive running at steady medium speed, regular rapid exhaust chuffs, heard from the wagon behind, " + REC]),
	"moto_run": (1, 8.0, ["Motorcycle", "Engine", "Vehicle"], ["Old dirt bike motorcycle engine at constant high speed, alongside, steady, " + REC]),
	"car_run": (1, 8.0, ["Car", "Engine", "Truck", "Vehicle"], ["Old armoured pickup truck engine at constant speed on a dirt road, alongside, rattling body, steady, " + REC]),
	"rain": (1, 24.0, ["Rain"], ["Steady heavy rain falling on an empty city street at night, puddles, drops on metal sheets, no thunder, " + REC]),
	"storm": (1, 24.0, ["Wind", "Rain"], ["Violent storm wind gusts and driving rain in an empty city, sheet metal rattling, no thunder, " + REC]),
	"amb_night": (3, 30.0, ["Wind", "Outside", "Silence"], [
		"Abandoned city by the sea at night, low wind through empty streets, far faint waves, no birds, no traffic, tense and quiet, " + REC,
		"Ruined empty city street at night, soft wind, loose sheet metal creaking now and then far away, a distant dog barking once, quiet, " + REC,
		"Deserted harbour at night, gentle wind, distant ship hull groaning, halyards tapping very far away, quiet, " + REC]),
}
# Kısa sesler: tek uzun okumada aralıklı birkaç vuruş istenir, sonra vuruşlar ayrılır (ad -> çeşit, okuma sn, vuruşun en uzun hâli sn, etiketler, tarifler)
SERIES = {
	"casing": (6, 10.0, 1.3, MET + ["Coin"], ["Empty brass bullet casings dropping one at a time on concrete floor, bouncing and ringing, pauses between each", "Rifle shell casings falling on asphalt one by one, metallic tinkle"]),
	"shell": (3, 8.0, 0.9, ["Tap", "Bouncing", "Clatter", "Click", "Tick", "Knock", "Clink"], ["Empty shotgun shells dropping on concrete one at a time, light plastic and brass clatter, pauses between"]),
	"ricochet": (5, 10.0, 1.2, ["Ricochet", "Whoosh", "Ping", "Arrow", "Gunshot", "Whip", "Ding", "Bang"], ["Bullet ricochets, western style whine, one after another with pauses", "Bullets hitting rocks and ricocheting with a whizzing whine, separate shots"]),
	"impact_dirt": (4, 8.0, 0.6, ["Thump", "Thud", "Gunshot", "Slap", "Crushing", "Dirt", "Bang"], ["Bullets hitting the dirt ground one at a time, thud and debris, no gun sound", "Bullet impacts in soil and gravel, separate hits with pauses"]),
	"armor": (3, 8.0, 0.8, MET + ["Ping"], ["Bullets hitting a steel plate target one at a time, loud metal ping, no gun sound", "Bullet impacts on thick metal, separate hits with pauses"]),
	"hit_flesh": (5, 8.0, 0.5, ["Slap", "Squish", "Thump", "Thud", "Splash", "Whack", "Crushing", "Splat"], ["Bullet impacts into meat, wet thuds one at a time with pauses", "Punching raw meat, wet heavy smacks, separate hits"]),
	"headshot": (4, 8.0, 0.8, ["Crack", "Squish", "Splash", "Crushing", "Breaking", "Smash", "Crunch", "Splat"], ["Skull crushed, bone crack with wet splat, separate gore hits with pauses", "Watermelon smashed with a hammer, wet crack and splatter, one at a time"]),
	"splat": (3, 8.0, 0.8, ["Splash", "Squish", "Slap", "Splat", "Thump"], ["Wet meat dropped on the floor, splat, one at a time with pauses"]),
	"bloat": (3, 8.0, 1.5, ["Splash", "Squish", "Explosion", "Burst", "Splat", "Crushing", "Smash"], ["Water balloon full of slime bursting, big wet splatter, one at a time with pauses", "Gory body explosion, wet burst and splatter of guts, separate with pauses"]),
	"impact_kum": (3, 8.0, 0.7, ["Thump", "Thud", "Slap", "Sand", "Whack"], ["Heavy punches on a sandbag, dull thuds, one at a time with pauses"]),
	"impact_hurda": (4, 8.0, 0.9, MET, ["Kicking a car door and sheet metal, loud rattling bangs, one at a time with pauses"]),
	"impact_celik": (3, 10.0, 1.3, MET + ["Boom"], ["Sledgehammer hitting a large steel gate, loud metal bang with resonance, one at a time with pauses"]),
	"bit_metal": (3, 8.0, 0.9, MET, ["Metal pipe pieces dropped on concrete, clang, one at a time with pauses"]),
	"bit_tin": (3, 8.0, 0.9, MET, ["Thin sheet metal dropped on the ground, clatter, one at a time with pauses"]),
	"bit_wood": (3, 8.0, 0.7, WOOD, ["Wooden planks dropped on the ground, one at a time with pauses"]),
	"bit_stone": (3, 8.0, 0.8, ["Stone", "Rock", "Knock", "Tap", "Crushing", "Thump", "Gravel", "Clatter", "Crack"], ["Bricks and rocks falling on the street, one at a time with pauses"]),
	"bit_sand": (3, 8.0, 0.9, ["Sand", "Rustle", "Pour", "Thump", "Gravel", "Thud", "Crunch"], ["Sandbags dropped on the ground, heavy soft thud, one at a time with pauses"]),
	"bit_rubber": (3, 8.0, 0.8, ["Bounc", "Thump", "Thud", "Basketball"], ["Car tires dropped on the ground, rubbery thud and bounce, one at a time with pauses"]),
	"scrap": (3, 8.0, 0.8, MET, ["Metal scrap and bolts thrown into a metal bucket, one handful at a time with pauses"]),
	"crate_hit": (3, 8.0, 0.9, WOOD, ["Wooden crates dropped and breaking on the ground, one at a time with pauses"]),
	"climb": (3, 8.0, 0.8, ["Scrape", "Rustle", "Clatter", "Metal", "Rub", "Scratch", "Bang", "Knock", "Walk"], ["Person climbing over a wooden and metal barricade, hands and boots scraping, clattering"]),
	"crawl": (3, 8.0, 1.2, ["Rustle", "Scrape", "Walk", "Rub", "Crumpl", "Crushing", "Scratch", "Shuffl", "Gravel"], ["Person dragging their body across gravel and asphalt, slow scraping drags with pauses"]),
	"giant_step": (3, 10.0, 1.2, ["Thump", "Thud", "Boom", "Explosion", "Rumble", "Walk", "Footsteps", "Stomp"], ["Giant monster footsteps, huge ground shaking stomps, slow with long pauses", "Dinosaur heavy footsteps, deep earth shaking thuds, slow"]),
	"camp_hammer": (4, 12.0, 1.5, ["Hammer", "Clang", "Tools", "Metal", "Bang", "Tap", "Clink", "Anvil"], ["Blacksmith hammering on an anvil", "Hammering metal in a workshop, slow strikes"]),
	"camp_pots": (3, 10.0, 1.4, ["Dishes", "Clatter", "Cutlery", "Clink", "Metal", "Chink", "Tools", "Frying"], ["Cooking pots and metal plates clattering in a camp kitchen", "Dishes, pots and pans clinking"]),
	"camp_shovel": (3, 10.0, 1.4, ["Shovel", "Scrape", "Gravel", "Crunch", "Tools", "Crushing", "Dirt", "Digging"], ["Shoveling coal", "Shovel digging into gravel, repeated"]),
	"camp_steps": (4, 10.0, 1.8, ["Walk", "Footsteps", "Crunch", "Run", "Gravel"], ["Footsteps in boots on gravel, walking slowly"]),
	"explosion_small": (4, 12.0, 2.6, GUN, ["Hand grenade explosions, one at a time with long pauses", "Grenade blast outdoors with debris, separate explosions"]),
	"coal_hit": (3, 8.0, 1.0, ["Crushing", "Stone", "Clatter", "Sizzle", "Crackle", "Thump", "Gravel", "Smash", "Fire", "Breaking"], ["Pile of rocks smashing on the ground and scattering, one at a time with pauses"]),
	"coal_throw": (2, 8.0, 0.9, MET + ["Whoosh", "Scrape", "Shovel", "Swoosh"], ["Shovel swung through the air, heavy metal whoosh, one at a time with pauses"]),
	"chain_hit": (2, 8.0, 1.3, MET, ["Heavy chain slammed against metal, one at a time with pauses"]),
	"chain_pull": (3, 8.0, 1.3, MET, ["Heavy iron chain pulled and tightened, rattling, one at a time with pauses"]),
	"horn_break": (2, 6.0, 1.2, MET + ["Static", "Buzz", "Crush", "Glass"], ["Electric device smashed, metal crunch and electrical sparks, one at a time with pauses"]),
	"radio": (4, 8.0, 0.6, ["Static", "Radio", "Click", "White noise", "Buzz", "Hiss"], ["Walkie talkie radio static bursts and beeps, one at a time with pauses", "Police radio squelch static, short bursts"]),
	"whistle": (3, 8.0, 1.2, ["Whistl", "Whoosh", "Missile", "Arrow", "Jet", "Fixed-wing", "Wind", "Aircraft"], ["Bombs falling, descending whistle", "Artillery shells whistling overhead, incoming, no explosion"]),
	"attack": (5, 8.0, 0.9, ZOM, ["Zombie attacking and biting, vicious snarls, one at a time with pauses"]),
}
# aynı ada daha kısa, sade tarifler (ilk okumalar zayıf çıkanlar)
AGAIN = {
	"wagon_creak": (3, 6.0, ONE["wagon_creak"][2] + ["Door"], ["Old wooden ship creaking slowly", "Rusty metal creaking and groaning slowly", "Train wagon creaking and squeaking"]),
	"camp_fire": (4, 8.0, ["Fire", "Crackle"], ["Campfire crackling", "Fireplace, wood fire crackling and popping, close"]),
	"camp_weld": (3, 6.0, ONE["camp_weld"][2], ["Arc welding, electric sparks crackling", "Welder welding metal in a workshop"]),
	"gate": (2, 4.0, MET + ["Squeak", "Creak", "Door", "Sliding door"], ["Rusty iron gate creaking open", "Heavy metal sliding gate opening with squeaky wheels and a clank"]),
	"chain_swing": (1, 4.0, ["Chain", "Jingle", "Whoosh", "Rattle", "Metal", "Clink", "Swoosh"], ["Swinging a heavy chain in circles, whoosh whoosh whoosh with rattling chain links"]),
	"chain_snap": (1, 2.5, MET + ["Whip", "Crack"], ["Metal chain breaking, loud snap and links falling on the ground"]),
	"horn_hum": (1, 3.0, ["Hum", "Static", "Buzz", "Feedback", "Mains", "Noise"], ["Microphone feedback and electric hum from an old loudspeaker", "Electrical hum and buzz of an amplifier switching on"]),
	"power_down": (1, 3.5, ["Hum", "Engine", "Power", "Mechanical", "Mains", "Whir", "Fan", "Idling"], ["Generator engine shutting down and stopping", "Diesel generator stalling and dying"]),
	"moto_run": (1, 8.0, ["Motorcycle", "Engine", "Vehicle"], ["Motorcycle engine running at constant speed"]),
	"amb_night": (3, 30.0, ["Wind", "Outside", "Silence", "Howl", "Rustl"], ["Gentle wind blowing through an abandoned city at night", "Quiet night wind, distant metal creaks, empty street ambience", "Soft night wind and distant sea waves, calm"]),
}

# --- işleme (gen_sfx_real.py --build)
BODY = {"rifle", "rifle2", "smg", "smg2", "mg", "shotgun", "sniper"}      # tek atışlar gerçek kayıttan: gen_guns_real.py
BLAST = {"explosion", "explosion_small", "mortar", "thump", "thunder"}
DEEP = {"explosion", "explosion_small", "mortar", "thump", "thunder", "roar_boss", "roar", "giant_step", "train_depart", "horn", "truck_crash", "collapse", "rail_run", "loco_run"}
# gürlük: önceki seslerin düzeyi tools/sfx_level.json'da; burada ona eklenen dB
GAIN = {"explosion": 3, "explosion_small": 3, "mortar": 3, "thump": 3, "horn": 1, "train_depart": 2, "casing": 1, "ricochet": 1, "crumble": 1, "collapse": 2, "flame": 2}
# yeni adların düzeyi (dB)
CUT = {"train_depart": 15.5, "horn": 4.2}      # en uzun süre (sn)
LEVEL = {"signal": -14, "train_whistle": -15, "train_brake": -17, "camp_saw": -15, "camp_pots": -15, "camp_talk": -16, "camp_steps": -17, "camp_cough": -15, "camp_shovel": -15, "camp_fire": -17, "camp_hammer": -12, "camp_wrench": -14, "camp_weld": -15, "loco_run": -24}
