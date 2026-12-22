const THEMES = {
  forest: { label: "enchanted wilderness", defaultSetting: "Enchanted Wilds", collectible: "spirit seeds", enemies: "thorn wraiths", exit: "heartwood gate" },
  cyber: { label: "neon city", defaultSetting: "Neon District", collectible: "data shards", enemies: "sentinel drones", exit: "transit portal" },
  ocean: { label: "underwater frontier", defaultSetting: "Sunken Frontier", collectible: "memory pearls", enemies: "abyssal sentries", exit: "tidal gate" },
  desert: { label: "desert frontier", defaultSetting: "Glass Dunes", collectible: "sunstones", enemies: "dune stalkers", exit: "sun gate" },
  ice: { label: "frozen frontier", defaultSetting: "Frostbound Frontier", collectible: "aurora shards", enemies: "frost wraiths", exit: "aurora gate" },
  ember: { label: "volcanic realm", defaultSetting: "Ember Wastes", collectible: "ember cores", enemies: "ash hounds", exit: "fire gate" },
  cosmic: { label: "deep-space frontier", defaultSetting: "Outer Rim", collectible: "star fragments", enemies: "void hunters", exit: "airlock" },
  haunt: { label: "haunted grounds", defaultSetting: "Hollow Manor", collectible: "soul lanterns", enemies: "hollow spirits", exit: "crypt gate" },
  royal: { label: "forgotten kingdom", defaultSetting: "Crownlands", collectible: "ancient seals", enemies: "stone guardians", exit: "royal gateway" }
};

const THEME_RULES = [
  { key: "cosmic", terms: ["space station", "spaceship", "starship", "outer space", "galaxy", "orbit", "planet", "moon base", "mars", "cosmic", "alien world"] },
  { key: "haunt", terms: ["haunted mansion", "haunted", "horror", "ghost", "graveyard", "crypt", "vampire", "gothic", "spooky", "abandoned asylum"] },
  { key: "ocean", terms: ["underwater city", "underwater", "ocean", "deep sea", "shipwreck", "submarine", "coral reef", "pirate ship", "pirate", "island", "sea"] },
  { key: "forest", terms: ["enchanted forest", "mushroom forest", "forest temple", "forest", "woodland", "jungle", "mushroom", "fairy", "garden", "grove", "nature"] },
  { key: "desert", terms: ["glass dunes", "desert city", "desert", "sahara", "dunes", "dune", "egypt", "canyon", "oasis", "western"] },
  { key: "ice", terms: ["ice castle", "glacier", "blizzard", "arctic", "frozen", "snow", "frost", "winter", "ice"] },
  { key: "ember", terms: ["volcanic island", "volcano", "volcanic", "lava", "magma", "inferno", "molten", "ember", "fire", "ash"] },
  { key: "royal", terms: ["medieval kingdom", "castle", "kingdom", "knight", "wizard", "dungeon", "medieval", "fantasy", "dragon", "dragons", "mythical", "magic", "sky islands", "floating islands"] },
  { key: "cyber", terms: ["cyberpunk", "neon", "robot", "android", "futuristic", "computer", "digital", "hacker", "high tech", "city streets", "city"] }
];

const STYLE_RULES = [
  { key: "stealth", label: "Stealth", terms: ["stealth", "sneak", "sneaking", "infiltrate", "undetected", "avoid detection", "stay hidden", "hide from"] },
  { key: "puzzle", label: "Puzzle", terms: ["puzzle", "riddle", "logic", "switches", "levers", "solve", "escape room", "brain teaser"] },
  { key: "mystery", label: "Mystery", terms: ["mystery", "detective", "investigate", "investigation", "clues", "crime scene", "solve the case"] },
  { key: "rescue", label: "Rescue", terms: ["rescue", "save the", "free the", "escort", "missing crew", "survivors"] },
  { key: "survival", label: "Survival", terms: ["survive", "survival", "waves", "horde", "last stand", "defend", "hold out"] },
  { key: "evasion", label: "Evasion", terms: ["dodge", "dodging", "evade", "evading", "avoid attacks"] },
  { key: "parkour", label: "Parkour", terms: ["platformer", "platforming", "parkour", "jumping", "jump across", "side scrolling", "climb"] },
  { key: "exploration", label: "Exploration", terms: ["explore", "exploration", "discover", "expedition", "adventure", "ancient ruins"] }
];

const MODE_LABELS = { explorer: "Exploration", platformer: "Platforming", arena: "Survival arena" };

const SETTING_RULES = [
  ["underwater city", "Sunken City"], ["space station", "Derelict Space Station"],
  ["haunted mansion", "Haunted Mansion"], ["forest temple", "Overgrown Temple"],
  ["mushroom forest", "Mushroom Forest"], ["sky islands", "Sky Islands"],
  ["floating islands", "Floating Isles"], ["pirate ship", "Ghost Ship"],
  ["ice castle", "Frost Castle"], ["volcanic island", "Volcanic Island"],
  ["desert city", "Lost Desert City"], ["moon base", "Lunar Outpost"],
  ["jungle temple", "Jungle Temple"], ["neon city", "Neon City"]
];

const UNSUPPORTED_RULES = [
  { label: "vehicle physics and racing", terms: ["racing", "race car", "race cars", "car chase", "driving game", "drive a car", "vehicles", "vehicle"] },
  { label: "sports rules and teams", terms: ["soccer", "football", "basketball", "baseball", "tennis match"] },
  { label: "building and crafting systems", terms: ["city builder", "base building", "crafting", "farming", "build a village"] },
  { label: "branching dialogue and RPG progression", terms: ["rpg", "role playing", "branching dialogue", "dialogue choices", "conversation system"] },
  { label: "ranged weapon combat", terms: ["shooter", "shooting", "gunplay", "first person shooter"] },
  { label: "boss fights and player combat", terms: ["boss", "boss fight", "boss battle", "combat", "fight enemies", "battle", "attack enemies"] },
  { label: "multiplayer and networked play", terms: ["multiplayer", "co op", "cooperative", "coop", "pvp", "player versus player"] },
  { label: "large open-world streaming", terms: ["open world", "open-world", "sandbox world", "massive world"] },
  { label: "flight and mounted traversal", terms: ["dragon riding", "ride a dragon", "flying mounts", "flight mechanics", "fly a spaceship", "spaceship pilot"] }
];

function normalize(value) {
  return String(value || "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
}

function contains(text, term) {
  return (" " + text + " ").includes(" " + normalize(term) + " ");
}

function scoreTerms(text, terms) {
  return terms.reduce((score, term) => score + (contains(text, term) ? (term.includes(" ") ? 3 : 1) : 0), 0);
}

function chooseRule(text, rules, fallback) {
  let best = fallback;
  let bestScore = 0;
  for (const rule of rules) {
    const score = scoreTerms(text, rule.terms);
    if (score > bestScore) {
      best = rule.key;
      bestScore = score;
    }
  }
  return best;
}

function titleCase(value) {
  return value.split(" ").filter(Boolean).map(word => word[0].toUpperCase() + word.slice(1)).join(" ");
}

function inferSetting(text, themeKey) {
  for (const [term, label] of SETTING_RULES) {
    if (contains(text, term)) return label;
  }
  const match = text.match(/\b(?:in|inside|through|across|beneath|under|around|within|on|at)\s+(?:the|a|an)\s+([a-z ]{3,42})/);
  if (match) {
    const candidate = match[1].split(/\b(?:while|where|with|and|collect|avoid|find|escape|before|after|that|who)\b/)[0].trim();
    const words = candidate.split(/\s+/).filter(word => !["game", "world", "adventure", "level"].includes(word));
    if (words.length && words.length <= 4) return titleCase(words.join(" "));
  }
  return THEMES[themeKey].defaultSetting;
}

function buildTitle(setting, themeKey, normalizedPrompt) {
  const hash = Array.from(normalizedPrompt).reduce((value, char) => (Math.imul(value ^ char.charCodeAt(0), 16777619) >>> 0), 2166136261);
  const templates = ["Echoes of the ", "Secrets of the ", "Beyond the "];
  if (setting !== THEMES[themeKey].defaultSetting) return templates[hash % templates.length] + setting;
  const fallback = {
    forest: ["The Lumenwilds", "Whispering Canopy", "Verdant Echo"],
    cyber: ["Neon Afterglow", "Circuit Breaker", "City of Signals"],
    ocean: ["Below the Blue", "Abyssal Reach", "Tide of Stars"],
    desert: ["Sunfall Expedition", "The Glass Dunes", "Last Light Caravan"],
    ice: ["Frostfall Frontier", "The Quiet Glacier", "Aurora Run"],
    ember: ["Ashen Horizon", "Emberwake", "Cindersong"],
    cosmic: ["The Far Star", "Beyond the Airlock", "Signal from Orion"],
    haunt: ["Hollow Hours", "The Last Lantern", "Whispers at Midnight"],
    royal: ["Crownfall", "The Forgotten Oath", "Kingdom of Ash"]
  };
  const choices = fallback[themeKey] || fallback.forest;
  return choices[hash % choices.length];
}

export function interpretGamePrompt(description, requestedMode = "auto") {
  const rawPrompt = String(description || "A mysterious adventure").trim().slice(0, 500);
  const text = normalize(rawPrompt);
  const themeKey = chooseRule(text, THEME_RULES, "forest");
  const matchedStyles = STYLE_RULES.filter(rule => scoreTerms(text, rule.terms) > 0).map(rule => rule.key);
  const detectedStyle = chooseRule(text, STYLE_RULES, "exploration");
  const mode = ["explorer", "platformer", "arena"].includes(requestedMode)
    ? requestedMode
    : detectedStyle === "parkour" ? "platformer"
    : detectedStyle === "survival" || detectedStyle === "evasion" || contains(text, "arena") || contains(text, "dodge") ? "arena"
    : "explorer";
  const setting = inferSetting(text, themeKey);
  const theme = THEMES[themeKey];
  const unsupported = UNSUPPORTED_RULES.filter(rule => rule.terms.some(term => contains(text, term))).map(rule => rule.label);
  if (matchedStyles.includes("puzzle")) unsupported.push("multi-step puzzle logic and stateful mechanisms");
  if (matchedStyles.includes("mystery")) unsupported.push("investigative clue logic and case-solving");
  if (matchedStyles.includes("rescue")) unsupported.push("NPC rescue and escort interactions");
  if (matchedStyles.includes("survival")) unsupported.push("timed enemy waves and survival progression");
  if (matchedStyles.includes("stealth") && mode === "platformer") unsupported.push("stealth detection in the platformer runtime");
  if (matchedStyles.includes("parkour") && mode !== "platformer") unsupported.push("precision platforming mechanics in the selected mode");
  if (matchedStyles.includes("survival") && mode !== "arena") unsupported.push("survival-arena enemy behavior in the selected mode");
  const styleLabel = STYLE_RULES.find(rule => rule.key === detectedStyle)?.label || "Adventure";
  const preview = unsupported.length
    ? "Best-fit prototype: " + styleLabel + " " + MODE_LABELS[mode] + " in " + setting + ". Not implemented yet: " + unsupported.join(", ") + "."
    : "Planned game: " + styleLabel + " " + MODE_LABELS[mode] + " in " + setting + ".";
  return {
    mode,
    themeKey,
    style: detectedStyle,
    matchedStyles,
    styleLabel,
    setting,
    collectibleName: theme.collectible,
    enemyName: theme.enemies,
    exitName: theme.exit,
    title: buildTitle(setting, themeKey, text),
    preview,
    unsupported
  };
}

export function buildPromptObjective(intent, itemCount) {
  const count = Math.max(1, Number(itemCount) || 1);
  const items = count + " " + intent.collectibleName;
  if (intent.style === "stealth") return "Avoid the " + intent.enemyName + ", recover all " + items + ", then slip through the " + intent.exitName + ".";
  if (intent.style === "puzzle") return "Prototype approximation: collect all " + items + " and reach the " + intent.exitName + ". Multi-step puzzle logic is not implemented yet.";
  if (intent.style === "mystery") return "Prototype approximation: collect all " + items + " and reach the " + intent.exitName + ". Investigation and case-solving logic are not implemented yet.";
  if (intent.style === "rescue") return "Prototype approximation: collect all " + items + " and reach the " + intent.exitName + ". NPC rescue and escort interactions are not implemented yet.";
  if (intent.style === "survival" && intent.mode !== "arena") return "Prototype approximation: avoid the " + intent.enemyName + ", collect all " + items + ", and reach the " + intent.exitName + ". Survival-arena behavior is not implemented in this mode.";
  if (intent.style === "survival") return "Survive the roaming " + intent.enemyName + ", gather all " + items + ", and activate the " + intent.exitName + ". Timed waves are not implemented.";
  if (intent.style === "evasion") return "Dodge the roaming " + intent.enemyName + ", gather all " + items + ", and reach the " + intent.exitName + ".";
  if (intent.style === "parkour" && intent.mode !== "platformer") return "Prototype approximation: collect all " + items + " and reach the " + intent.exitName + ". Precision platforming is not implemented in this mode.";
  if (intent.style === "parkour") return "Leap across the course, collect all " + items + ", and reach the " + intent.exitName + ".";
  return "Explore " + intent.setting + ", collect all " + items + ", and reach the " + intent.exitName + ".";
}
