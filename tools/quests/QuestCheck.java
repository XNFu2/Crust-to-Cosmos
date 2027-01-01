import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.google.gson.JsonPrimitive;
import dev.ftb.mods.ftblibrary.snbt.SNBT;
import net.minecraft.nbt.*;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.regex.*;
import java.util.zip.ZipFile;

/** Static authoring checks. Real component resolution still needs a running game. */
class QuestCheck {
    static final Set<String> ids = new HashSet<>(), resources = new HashSet<>(), items = new TreeSet<>();
    static final Map<String, List<String>> graph = new TreeMap<>();
    static final Set<String> mandatory = new HashSet<>(), translated = new HashSet<>();
    static final String GROUND = "47C1010000000000", LAUNCH = "47C1020000000000", SPACE = "47C1030000000000";
    static final String GUIDES = "47C1040000000000", LAUNCH_EXIT = "47C10221CE360900";
    static final Map<String, String> GROUP_NAMES = Map.of(GROUND, "&#69DEFFⅠ  地面时代", LAUNCH, "&#FFD074Ⅱ  发射时代",
        SPACE, "&#C7A3FFⅢ  深空时代", GUIDES, "&#7DE7BC+  实用指南");
    static final Set<String> GUIDE_PAGES = Set.of("ctc_04_market", "ctc_04_tools", "ctc_02_energy_map");
    static final Set<String> MARKET_READING = Set.of("47C104B58C77CE00", "47C104A45BD04700");
    static final String SHOP_BLOCK = "47C101440DCD7000", IRON_PLATE = "47C1010000100600";
    static final String GROUND_EXIT = "47C1010000011400", FINAL_EXIT = "47C103FFFFFFFE00";
    // depart_luna is an internal prerequisite, not a quest objective.
    static final Set<String> LAUNCH_OBJECTIVES = Set.of("crust_to_cosmos:launch/return_sample", "crust_to_cosmos:launch/relaunch");
    static final String WARP_FLIGHT = "adv_rocketry:normal/givingitallshesgot";
    static final Set<String> advancementRefs = new HashSet<>(), formationFiles = new HashSet<>();
    static final Set<String> tables = new TreeSet<>(), usedTables = new TreeSet<>(), prizes = new HashSet<>();
    static final Set<String> foodPrizes = new HashSet<>();
    static final String FOOD_TABLE = "47C1F00D00000001", FOOD_ENTRIES = "47C1F00D000001", FOOD_FILE = "ctc_food_early.snbt";
    static final Set<String> FOOD_ITEMS = Set.of(
        "minecraft:bread", "minecraft:baked_potato", "minecraft:apple", "minecraft:carrot",
        "minecraft:cooked_beef", "minecraft:cooked_porkchop", "minecraft:cooked_chicken",
        "minecraft:cooked_mutton", "minecraft:cooked_rabbit", "minecraft:cooked_salmon",
        "farmersdelight:egg_sandwich", "farmersdelight:chicken_sandwich",
        "farmersdelight:bacon_sandwich", "farmersdelight:stuffed_potato",
        "farmersdelight:beef_stew", "minecraft:golden_carrot", "minecraft:golden_apple");
    static final Map<String, Integer> tableOrder = new TreeMap<>();
    static final Map<String, Set<String>> tableItems = new HashMap<>();
    static final String ZOOM = "47C101AECD421800";
    static long coins;
    static String companion;
    static boolean economy, economyProvider;
    static boolean requiresWarpFlight;
    static final Map<String, Set<Integer>> orders = new TreeMap<>();
    static final String HOME = "欢迎来到地壳与星海";
    // Guide tasks retain their own original reward stages and prerequisites.
    static final Map<String, CompoundTag> quests = new TreeMap<>();
    static final Map<String, String> questGroups = new TreeMap<>();
    static final Map<String, String> chapters = new TreeMap<>(), links = new TreeMap<>();
    static final Map<String, Set<String>> navigation = new TreeMap<>();
    static final Set<String> SHAPES = Set.of("circle", "square", "rsquare", "diamond", "gear", "pentagon", "hexagon", "octagon", "heart", "none");
    static int curves, choices, images, arrivals, hidden, observations, modelHints, checkmarks, standaloneGround;
    static String title(String key) {
        translated.add(key + ".title");
        String name = locale.getString(key + ".title");
        require(name.matches(".*[\\p{IsHan}].*") && name.equals(name.strip()), "Expected Chinese display name for " + key + " got " + name);
        return name;
    }
    static void textLines(String key) {
        translated.add(key);
        require(locale.getList(key, Tag.TAG_STRING).stream().anyMatch(line -> !line.getAsString().isBlank()),
            "Missing text " + key);
    }
    static void optionalTitle(String key) {
        if (!locale.contains(key)) return;
        translated.add(key);
        require(!locale.getString(key).isBlank(), "Blank title " + key);
    }
    static final String RESOURCE_ID = "[a-z0-9_.-]+:[a-z0-9_./-]+";
    static final Pattern FILTER = Pattern.compile("(item|item_tag)\\((" + RESOURCE_ID + ")\\)");
    static CompoundTag locale, enLocale;
    static JsonObject zhKjsLang, enKjsLang;
    static int objectives, files, rewards, milestones, supplyDraws, foodDraws;
    static void checkFtbqFormatting(String key, String raw) {
        String trimmed = raw.trim();
        require(!(trimmed.startsWith("[") && trimmed.endsWith("]"))
            && !(trimmed.startsWith("{") && trimmed.endsWith("}")),
            "Unexpected bracket/brace wrapper in " + key + ": " + raw);
        if (raw.indexOf('{') < 0 && raw.indexOf('&') < 0 && raw.indexOf('§') < 0) return;
        char[] a = raw.toCharArray();
        boolean sub = false;
        for (int i = 0; i < a.length; i++) {
            boolean escaped = i > 0 && a[i - 1] == '\\';
            boolean end = i == a.length - 1;
            if (sub) {
                require(a[i] != '{', "Nested substitute in " + key + ": " + raw);
                if (a[i] == '}') sub = false;
                else require(!end, "Unclosed '{' in " + key + ": " + raw);
            } else if (!escaped) {
                if (a[i] == '&' || a[i] == '§') {
                    require(!end, "Cannot end string with '" + a[i] + "' in " + key + ": " + raw);
                    i++;
                    if (a[i] == '#') {
                        require(i + 6 < a.length && raw.substring(i + 1, i + 7).matches("[0-9A-Fa-f]{6}"),
                            "Invalid hex color code in " + key + ": " + raw);
                        i += 6;
                    } else {
                        require(a[i] != ' ', "Must escape whitespace after '&' with \\& in " + key + ": " + raw);
                        require("0123456789abcdefklmnorABCDEFKLMNOR".indexOf(a[i]) >= 0,
                            "Invalid formatting code '" + a[i] + "' in " + key + ": " + raw);
                    }
                } else if (a[i] == '{') {
                    require(!end, "Cannot end string with '{' in " + key + ": " + raw);
                    sub = true;
                }
            }
        }
        require(!sub, "Unclosed '{' in " + key + ": " + raw);
    }
    static void checkEnglishLocale() {
        require(enLocale != null, "Missing English locale data");
        require(enLocale.getAllKeys().equals(locale.getAllKeys()), "English locale keyset mismatch with zh_cn.snbt");
        for (String key : locale.getAllKeys()) {
            Tag zhTag = locale.get(key), enTag = enLocale.get(key);
            require(zhTag != null && enTag != null && zhTag.getId() == enTag.getId(),
                "English locale tag type mismatch for " + key);
            if (zhTag.getId() == Tag.TAG_STRING) {
                String zhVal = locale.getString(key);
                checkFtbqFormatting("zh_cn:" + key, zhVal);
                String val = enLocale.getString(key);
                require(!val.isBlank() && val.equals(val.strip()), "Blank or untrimmed English value for " + key);
                require(!val.matches("(?s).*[\\p{IsHan}].*"), "CJK character found in English value for " + key + ": " + val);
                checkFtbqFormatting("en_us:" + key, val);
            } else if (zhTag.getId() == Tag.TAG_LIST) {
                var zhList = locale.getList(key, Tag.TAG_STRING);
                var enList = enLocale.getList(key, Tag.TAG_STRING);
                require(enList.size() == zhList.size(), "English paragraph count mismatch for " + key);
                for (int i = 0; i < enList.size(); i++) {
                    checkFtbqFormatting("zh_cn:" + key + "[" + i + "]", zhList.getString(i));
                    String line = enList.getString(i);
                    require(!line.isBlank(), "Blank English line for " + key + "[" + i + "]");
                    require(!line.matches("(?s).*[\\p{IsHan}].*"), "CJK character found in English line for " + key + "[" + i + "]: " + line);
                    checkFtbqFormatting("en_us:" + key + "[" + i + "]", line);
                }
            }
        }
        checkFtbqFormatting("self-test", "Shop \\& Field Radio");
        boolean rejectedBadAmp = false;
        try {
            checkFtbqFormatting("self-test", "Shop & Field Radio");
        } catch (IllegalStateException expected) {
            rejectedBadAmp = true;
        }
        require(rejectedBadAmp, "Formatter check failed to reject unescaped '& '");
        GROUP_NAMES.forEach((gid, zhName) -> {
            String key = "chapter_group." + gid + ".title";
            String color = zhName.substring(0, 8);
            require(enLocale.getString(key).startsWith(color), "English group color prefix mismatch for " + key);
        });
        var enChapters = new HashSet<String>();
        for (String chId : chapters.values()) {
            String enTitle = enLocale.getString("chapter." + chId + ".title");
            require(enChapters.add(enTitle), "Duplicate English chapter title: " + enTitle);
        }
        System.out.printf("English locale OK: keys=%d chapters=%d (FTBQ formatting verified zh+en)%n", enLocale.getAllKeys().size(), enChapters.size());
    }
    static CompoundTag read(Path p) throws IOException {
        files++;
        return SNBT.readLines(Files.readAllLines(p));
    }
    static void require(boolean value, String reason) {
        if (!value) throw new IllegalStateException(reason);
    }
    static String id(CompoundTag entry) {
        String code = entry.getString("id");
        boolean shape = code.matches("47C10[1234][0-9A-F]{10}") || code.matches("47C1F00D[0-9A-F]{8}");
        require(shape && ids.add(code), "Invalid or duplicate CTC ID " + code);
        return code;
    }
    static String file(String dir, String sub, String id) {
        String[] pair = id.split(":", 2);
        require(pair.length == 2, "Missing namespace " + id);
        return dir + "/" + pair[0] + "/" + sub + "/" + pair[1] + ".json";
    }
    static boolean hasResource(String path) {
        // check.ps1 puts vanilla resources and NeoForge's common tags on the classpath, outside mods/.
        return resources.contains(path) || (!path.contains("/crust_to_cosmos/") && QuestCheck.class.getResource("/" + path) != null);
    }
    static void item(CompoundTag item) {
        String key = item.getString("id");
        require(key.matches(RESOURCE_ID), "Invalid or missing item ID " + key);
        items.add(key);
        if (!key.equals("ftbfiltersystem:smart_filter")) return;
        String filter = item.getCompound("components").getString("ftbfiltersystem:filter");
        Matcher m = FILTER.matcher(filter);
        int found = 0;
        while (m.find()) {
            found++;
            if (m.group(1).equals("item")) {
                items.add(m.group(2));
            } else require(hasResource(file("data", "tags/item", m.group(2))), "Missing tag " + m.group(2));
        }
        String structure = m.replaceAll("#");
        require(structure.equals("#") || (found > 1 && structure.equals("or(" + "#".repeat(found) + ")")),
            "Unrecognised smart filter " + filter);
    }
    static void position(CompoundTag q, Set<String> positions) {
        String n = q.getString("id");
        require(!q.contains("shape") || SHAPES.contains(q.getString("shape")), "Unknown shape for " + n);
        require(!q.contains("size") || (Double.isFinite(q.getDouble("size")) && q.getDouble("size") > 0), "Invalid size " + n);
        double x = q.getDouble("x"), y = q.getDouble("y");
        require(q.contains("x", Tag.TAG_ANY_NUMERIC) && q.contains("y", Tag.TAG_ANY_NUMERIC) &&
            Double.isFinite(x) && Double.isFinite(y) && positions.add(x + "/" + y), "Invalid or duplicate position " + n);
    }
    static void dependencies(CompoundTag q, String n) {
        var deps = q.getList("dependencies", Tag.TAG_STRING).stream().map(Tag::getAsString).toList();
        require(!q.contains("dependencies") || q.contains("dependencies", Tag.TAG_LIST)
            && ((ListTag)q.get("dependencies")).size() == deps.size(), "Invalid dependency list " + n);
        // An ancestor is mandatory only when every prerequisite must be completed.
        require(!q.contains("dependency_requirement") || q.getString("dependency_requirement").equals("all_completed"),
            "Expected all_completed dependencies for " + n);
        int min = q.getInt("min_required_dependencies");
        require((min == 0 || min == deps.size()) && q.getInt("max_completable_dependents") == 0,
            "Partial or exclusive dependencies for " + n);
        require(deps.size() == new HashSet<>(deps).size(), "Duplicate dependency for " + n);
        graph.put(n, deps);
        if (!q.contains("dep_control_pts")) return;
        require(q.contains("dep_control_pts", Tag.TAG_COMPOUND), "Expected curve data for " + n);
        var curvesBySource = q.getCompound("dep_control_pts");
        for (String source : curvesBySource.getAllKeys()) {
            var points = curvesBySource.getList(source, Tag.TAG_DOUBLE);
            require(deps.contains(source) && points.size() == 4, "Invalid curve " + source + " -> " + n);
            for (int i = 0; i < 4; i++) require(Double.isFinite(points.getDouble(i)), "Nonfinite control point " + n);
            curves++;
        }
    }
    static void observation(CompoundTag task, String n) {
        String target = task.getString("to_observe");
        require(task.getString("observation_type").equals("block_entity") && task.contains("observe_type", Tag.TAG_INT)
            && task.getInt("observe_type") == 3 && task.contains("timer", Tag.TAG_LONG) && task.getLong("timer") == 20
            && target.matches(RESOURCE_ID + "\\{\\}"), "Expected a 20-tick block entity observation in " + n + " got " + task);
        String block = target.substring(0, target.length() - 2);
        require(!block.equals("crust_to_cosmos:electromagnetic_controller") && !block.equals("crust_to_cosmos:plasma_controller"),
            "Observe the formed machine, not its loose controller in " + n);
        require(hasResource(file("assets", "blockstates", block)), "Missing blockstate " + block + " in " + n);
        observations++;
    }
    static void foodRewardTable(Path path, CompoundTag table) {
        require(path.getFileName().toString().equals(FOOD_FILE) && table.contains("order_index", Tag.TAG_INT),
            "Wrong food table filename or order " + path);
        tableOrder.put("FFFFF", table.getInt("order_index"));
        require(table.getAllKeys().equals(Set.of("id", "order_index", "icon", "use_title", "loot_size", "rewards"))
            && table.contains("loot_size", Tag.TAG_INT) && table.getInt("loot_size") == 1
            && table.contains("use_title", Tag.TAG_BYTE) && table.getBoolean("use_title"),
            "Expected one visible food draw with no empty weight in " + FOOD_TABLE);
        String name = title("reward_table." + FOOD_TABLE);
        String enName = enLocale.getString("reward_table." + FOOD_TABLE + ".title");
        require(name.equals("前期干粮（随机一份）") && enName.equals("Early Rations (Random 1)"),
            "Food table title mismatch zh=" + name + " en=" + enName);
        var icon = table.getCompound("icon");
        item(icon);
        var components = icon.getCompound("components");
        var lore = components.getList("minecraft:lore", Tag.TAG_STRING);
        require((!icon.contains("count") || (icon.contains("count", Tag.TAG_INT) && icon.getInt("count") == 1))
            && FOOD_ITEMS.contains(icon.getString("id"))
            && components.getAllKeys().equals(Set.of("minecraft:custom_name", "minecraft:lore", "minecraft:hide_additional_tooltip"))
            && components.contains("minecraft:hide_additional_tooltip", Tag.TAG_COMPOUND)
            && lore.size() == 1, "Expected a named food icon in " + FOOD_TABLE);
        var marker = JsonParser.parseString(components.getString("minecraft:custom_name")).getAsJsonObject();
        var description = JsonParser.parseString(lore.getString(0)).getAsJsonObject();
        var plain = new JsonPrimitive(false);
        require(plain.equals(marker.get("italic")) && plain.equals(description.get("italic"))
            && new JsonPrimitive("gray").equals(description.get("color"))
            && marker.has("text") && !marker.get("text").getAsString().isBlank()
            && description.has("text") && !description.get("text").getAsString().isBlank(),
            "Unexpected food icon style in " + FOOD_TABLE);
        var entries = table.getList("rewards", Tag.TAG_COMPOUND);
        require(!entries.isEmpty() && entries.size() <= 254, "Invalid food prize pool size in " + FOOD_TABLE);
        var stacks = new HashSet<String>();
        for (int slot = 0; slot < entries.size(); slot++) {
            var entry = entries.getCompound(slot);
            String reward = id(entry);
            require(reward.equals(FOOD_ENTRIES + "%02X".formatted(slot + 1))
                && entry.getString("type").equals("item")
                && entry.getAllKeys().equals(Set.of("id", "type", "item", "count", "weight")),
                "Invalid food pool entry or extra reward behavior " + reward);
            var stack = entry.getCompound("item");
            item(stack);
            String it = stack.getString("id");
            int count = entry.getInt("count");
            require(stack.getAllKeys().equals(Set.of("id", "count")) && stack.contains("count", Tag.TAG_INT)
                && stack.getInt("count") == 1 && FOOD_ITEMS.contains(it)
                && entry.contains("count", Tag.TAG_INT) && count >= 1 && count <= 3
                && entry.contains("weight", Tag.TAG_INT) && entry.getInt("weight") > 0
                && stacks.add(it + "/" + count), "Unexpected or duplicate food " + stack + " / " + reward);
            foodPrizes.add(it);
            tableItems.computeIfAbsent(FOOD_TABLE, ignored -> new HashSet<>()).add(it);
        }
        require(foodPrizes.equals(FOOD_ITEMS) && tables.add(FOOD_TABLE), "Food table entries changed " + FOOD_TABLE);
    }
    static void rewardTable(Path path, CompoundTag table) {
        String key = id(table);
        if (key.equals(FOOD_TABLE)) {
            foodRewardTable(path, table);
            return;
        }
        require(key.matches("47C10[123]FFFF[0-9A-F]{3}[123]F0"), "Unexpected reward table " + key);
        int stage = key.charAt(5) - '0', tier = key.charAt(13) - '0';
        String variant = key.substring(10, 13);
        String suffix = variant.equals("000") ? "" : "_" + variant.toLowerCase(Locale.ROOT);
        require(path.getFileName().toString().equals("ctc_supply_" + stage + "_" + tier + suffix + ".snbt")
            && table.contains("order_index", Tag.TAG_INT), "Wrong table filename or order " + path);
        tableOrder.put(variant + stage + tier, table.getInt("order_index"));
        require(table.getAllKeys().equals(Set.of("id", "order_index", "icon", "use_title", "loot_size", "rewards"))
            && table.contains("loot_size", Tag.TAG_INT) && table.getInt("loot_size") == 1
            && table.contains("use_title", Tag.TAG_BYTE) && table.getBoolean("use_title"),
            "Expected one visible draw with no empty weight in " + key);
        String name = title("reward_table." + key);
        var icon = table.getCompound("icon");
        item(icon);
        var components = icon.getCompound("components");
        var lore = components.getList("minecraft:lore", Tag.TAG_STRING);
        // SINGLE_ITEM_CODEC can omit the default count when FTB Quests saves an icon.
        require(!icon.contains("count") || (icon.contains("count", Tag.TAG_INT) && icon.getInt("count") == 1),
            "Expected omitted count or integer 1 for the supply icon in " + key);
        require(icon.getString("id").equals("cyclic:dice")
            && components.getAllKeys().equals(Set.of("minecraft:custom_name", "minecraft:lore", "minecraft:hide_additional_tooltip"))
            && components.contains("minecraft:hide_additional_tooltip", Tag.TAG_COMPOUND)
            && lore.size() == 1, "Expected a named draw marker for JEI in " + key);
        var marker = JsonParser.parseString(components.getString("minecraft:custom_name")).getAsJsonObject();
        var description = JsonParser.parseString(lore.getString(0)).getAsJsonObject();
        var plain = new JsonPrimitive(false);
        require(plain.equals(marker.get("italic")) && plain.equals(description.get("italic"))
            && new JsonPrimitive("gray").equals(description.get("color")), "Unexpected supply icon style in " + key);
        int variantNum = Integer.parseInt(variant, 16);
        String titleKey = variantNum == 0 ? "supply.crust_to_cosmos.title" : "supply.crust_to_cosmos.title_variant";
        String stageKey = "supply.crust_to_cosmos.stage." + stage;
        String tierKey = "supply.crust_to_cosmos.tier." + tier;
        String loreKey = "supply.crust_to_cosmos.lore";
        require(new JsonPrimitive(titleKey).equals(marker.get("translate"))
            && new JsonPrimitive(loreKey).equals(description.get("translate")),
            "Expected translatable supply icon in " + key);
        var withArgs = marker.getAsJsonArray("with");
        int expectedArgs = variantNum == 0 ? 2 : 3;
        require(withArgs != null && withArgs.size() == expectedArgs
            && withArgs.get(0).isJsonObject() && new JsonPrimitive(stageKey).equals(withArgs.get(0).getAsJsonObject().get("translate"))
            && withArgs.get(1).isJsonObject() && new JsonPrimitive(tierKey).equals(withArgs.get(1).getAsJsonObject().get("translate"))
            && (variantNum == 0 || new JsonPrimitive(String.valueOf(variantNum + 1)).equals(withArgs.get(2))),
            "Unexpected supply icon args in " + key);
        for (String langKey : List.of(titleKey, stageKey, tierKey, loreKey)) {
            require(zhKjsLang.has(langKey) && enKjsLang.has(langKey), "Missing supply lang key " + langKey);
            require(!enKjsLang.get(langKey).getAsString().matches("(?s).*[\\p{IsHan}].*"),
                "CJK character found in English supply lang key " + langKey);
        }
        String zhRendered = variantNum == 0
            ? String.format(Locale.ROOT, zhKjsLang.get(titleKey).getAsString(),
                zhKjsLang.get(stageKey).getAsString(), zhKjsLang.get(tierKey).getAsString())
            : String.format(Locale.ROOT, zhKjsLang.get(titleKey).getAsString(),
                zhKjsLang.get(stageKey).getAsString(), zhKjsLang.get(tierKey).getAsString(), String.valueOf(variantNum + 1));
        String enRendered = variantNum == 0
            ? String.format(Locale.ROOT, enKjsLang.get(titleKey).getAsString(),
                enKjsLang.get(stageKey).getAsString(), enKjsLang.get(tierKey).getAsString())
            : String.format(Locale.ROOT, enKjsLang.get(titleKey).getAsString(),
                enKjsLang.get(stageKey).getAsString(), enKjsLang.get(tierKey).getAsString(), String.valueOf(variantNum + 1));
        String enName = enLocale.getString("reward_table." + key + ".title");
        require(name.equals(zhRendered) && enName.equals(enRendered),
            "Supply icon text mismatch in " + key + " zh=" + zhRendered + " en=" + enRendered);
        var entries = table.getList("rewards", Tag.TAG_COMPOUND);
        require(!entries.isEmpty() && entries.size() <= 254, "Invalid prize pool size in " + key);
        var stacks = new HashSet<String>();
        for (int slot = 0; slot < entries.size(); slot++) {
            var entry = entries.getCompound(slot);
            String reward = id(entry);
            int code = slot < 15 ? 0xF1 + slot : slot - 14;
            require(reward.equals(key.substring(0, 14) + "%02X".formatted(code)) && entry.getString("type").equals("item")
                && entry.getAllKeys().equals(Set.of("id", "type", "item", "count", "weight")),
                "Invalid pool entry or extra reward behavior " + reward);
            var stack = entry.getCompound("item");
            item(stack);
            String it = stack.getString("id");
            require(stack.getAllKeys().equals(Set.of("id", "count")) && stack.contains("count", Tag.TAG_INT)
                && stack.getInt("count") == 1 && !it.startsWith("factory_blocks:")
                && !Set.of("minecraft:air", "cyclic:dice", "ftbfiltersystem:smart_filter").contains(it),
                "Unexpected supply " + stack);
            int count = entry.getInt("count");
            require(entry.contains("count", Tag.TAG_INT) && count >= 1 && count <= 16
                && entry.contains("weight", Tag.TAG_INT) && entry.getInt("weight") > 0
                && stacks.add(it + "/" + count), "Duplicate prize or invalid count/weight " + reward);
            prizes.add(it);
            tableItems.computeIfAbsent(key, ignored -> new HashSet<>()).add(it);
        }
        tables.add(key);
    }
    static void questRewards(CompoundTag q, String n, String group, ListTag tasks, boolean market) {
        if (group.isEmpty() || market && MARKET_READING.contains(n)) {
            require(!q.contains("rewards"), "Reading guides must not issue rewards " + n);
            if (market) require(graph.get(n).isEmpty() && tasks.size() == 1
                && tasks.getCompound(0).getString("type").equals("checkmark"), "Invalid shop guide " + n);
            return;
        }
        if (market) {
            var task = tasks.getCompound(0);
            require(n.equals(SHOP_BLOCK) && graph.get(n).equals(List.of(IRON_PLATE)) && tasks.size() == 1
                && task.getString("type").equals("item") && task.getCompound("item").getString("id").equals("ftbeconomy:shop")
                && !task.getBoolean("optional_task") && !task.getBoolean("consume_items")
                && (!task.contains("count") || task.getLong("count") == 1), "Invalid shop objective " + n);
        }
        int stage = (group.equals(GUIDES) ? n : group).charAt(5) - '0';
        require(stage >= 1 && stage <= 3, "Unexpected reward stage " + n);
        var list = q.getList("rewards", Tag.TAG_COMPOUND);
        int expectedRewards = stage == 1 ? 3 : 2;
        require(list.size() == expectedRewards && !q.getBoolean("can_repeat"),
            "Expected " + expectedRewards + " non-repeatable rewards for " + n);
        var money = list.getCompound(0);
        var draw = list.getCompound(1);
        // Allow only the generated fields. A claim-all exclusion, team/auto override,
        // embedded table, choice, or loot reward must never slip through here.
        String prior = id(money);
        require((prior.equals(n.substring(0, 14) + "91") || (prior.startsWith(n.substring(0, 6)) && prior.endsWith("00")))
            && money.getAllKeys().equals(Set.of("id", "type", "amount"))
            && money.getString("type").equals("currency") && money.contains("amount", Tag.TAG_LONG),
            "Invalid personal currency reward " + n);
        require(id(draw).equals(n.substring(0, 14) + "92")
            && draw.getAllKeys().equals(Set.of("id", "type", "table_id"))
            && draw.getString("type").equals("random") && draw.contains("table_id", Tag.TAG_LONG),
            "Expected Claim All-compatible random reward with numeric table_id " + n);
        if (stage == 1) {
            var ration = list.getCompound(2);
            require(id(ration).equals(n.substring(0, 14) + "93")
                && ration.getAllKeys().equals(Set.of("id", "type", "table_id"))
                && ration.getString("type").equals("random") && ration.contains("table_id", Tag.TAG_LONG)
                && "%016X".formatted(ration.getLong("table_id")).equals(FOOD_TABLE),
                "Expected Claim All-compatible ground food reward " + n);
            usedTables.add(FOOD_TABLE);
            foodDraws++;
        }
        long needed = q.contains("quest_enhance_minimum_tasks") ? q.getInt("quest_enhance_minimum_tasks")
            : tasks.stream().filter(t -> !((CompoundTag)t).getBoolean("optional_task")).count();
        // The two new ordering constraints must not increase the previous payout or draw tier.
        String guidance = switch (n) {
            case "47C1034E5D826900" -> LAUNCH_EXIT;
            case "47C1038AEEA8A700" -> "47C102DAEA882100";
            default -> "";
        };
        long priced = graph.get(n).stream().filter(dep -> !dep.equals(guidance)).count();
        boolean advanced = needed > 1 || priced > 1 || tasks.stream().map(t -> ((CompoundTag)t).getString("type"))
            .anyMatch(type -> type.equals("observation") || type.equals("advancement"));
        int tier = q.getString("shape").equals("diamond") ? 3 : advanced ? 2 : 1;
        // Keep the original prices and tiers after the flint route split.
        boolean legacy = n.matches("47C1010000060[4-8]00");
        if (legacy) tier = n.equals("47C1010000060400") ? 2 : 1;
        String table = "%016X".formatted(draw.getLong("table_id"));
        require(tables.contains(table) && table.matches("47C10" + stage + "FFFF[0-9A-F]{3}" + tier + "F0"),
            "Wrong or missing reward table " + table + " for " + n);
        usedTables.add(table);
        int base = tier == 3 ? 50 : (legacy || mandatory.contains(n)) ? (tier == 2 ? 10 : 6) : (tier == 2 ? 4 : 2);
        long amount = n.equals(FINAL_EXIT) ? 500 : base << (stage - 1);
        require(money.getLong("amount") == amount, "Expected " + amount + " coins for " + n);
        coins += amount;
        supplyDraws++;
        rewards += list.size();
    }
    static void quest(CompoundTag q, String group, boolean market) {
        String n = id(q);
        quests.put(n, q);
        questGroups.put(n, group);
        require(!group.equals(GUIDES) || q.getBoolean("optional"), "Mandatory guide task " + n);
        boolean home = group.isEmpty();
        require(!q.contains("optional") || q.contains("optional", Tag.TAG_BYTE), "Invalid optional flag " + n);
        if (!q.getBoolean("optional")) mandatory.add(n);
        optionalTitle("quest." + n + ".title");
        item(q.getCompound("icon"));
        dependencies(q, n);
        ListTag tasks = q.getList("tasks", Tag.TAG_COMPOUND);
        if (n.equals(ZOOM)) require(home && graph.get(n).isEmpty() && tasks.size() == 1
            && tasks.getCompound(0).getString("type").equals("checkmark") && !q.contains("rewards"),
            "Expected independent zoom guide on welcome page");
        require(!tasks.isEmpty(), "Empty quest " + n);
        // FTBQ displays the single item's own name if the translation is omitted.
        if (tasks.size() > 1 || !tasks.getCompound(0).getString("type").equals("item") ||
                tasks.getCompound(0).getCompound("item").getString("id").equals("ftbfiltersystem:smart_filter"))
            require(!locale.getString("quest." + n + ".title").isBlank(), "Missing quest title " + n);
        if (locale.contains("quest." + n + ".quest_desc")) textLines("quest." + n + ".quest_desc");
        if (q.contains("quest_enhance_minimum_tasks")) {
            int min = q.getInt("quest_enhance_minimum_tasks");
            require(min > 0 && min <= tasks.size(), "Invalid minimum tasks " + n);
            choices++;
        }
        var observed = new HashSet<String>();
        var models = new HashSet<String>();
        for (Tag t : tasks) {
            var task = (CompoundTag)t;
            optionalTitle("task." + id(task) + ".title");
            objectives++;
            if (task.contains("optional_task")) {
                var stack = task.getCompound("item");
                String target = stack.getString("id");
                require(task.contains("optional_task", Tag.TAG_BYTE) && task.getBoolean("optional_task")
                    && task.getString("type").equals("item") && !q.contains("quest_enhance_minimum_tasks")
                    && task.contains("consume_items", Tag.TAG_BYTE) && !task.getBoolean("consume_items")
                    && stack.getInt("count") == 1 && models.add(target), "Unsafe or duplicate model hint " + n);
                modelHints++;
            }
            switch(task.getString("type")) {
                case "item" -> {
                    if (task.getCompound("item").getString("id").equals("immersiveengineering:blueprint")) {
                        String category = task.getCompound("item").getCompound("components").getString("immersiveengineering:blueprint");
                        require(task.getString("match_components").equals("strict") &&
                            Set.of("ctc_orbital", "components", "molds").contains(category), "Wrong blueprint " + n);
                    }
                    if (task.getCompound("item").getString("id").equals("gateways:gate_pearl")) {
                        var pearl = task.getCompound("item");
                        require(task.getString("match_components").equals("strict")
                            && pearl.getCompound("components").getString("gateways:gateway").equals("apotheosis:tiered/frontier"),
                            "Expected a strictly matched Frontier gateway pearl");
                    }
                    require(!task.getBoolean("consume_items") && (!task.contains("count") || task.getLong("count") > 0), "Unexpected delivery " + n);
                    item(task.getCompound("item"));
                }
                case "advancement" -> {
                    String a = task.getString("advancement");
                    require(a.matches(RESOURCE_ID) && hasResource(file("data", "advancement", a)),
                        "Unknown advancement " + a + " in " + n);
                    require(!formationFiles.contains(file("data", "advancement", a)),
                        "Use observation for multiblock formation " + a + " in " + n);
                    if (a.equals(WARP_FLIGHT) && mandatory.contains(n) &&
                        (!q.contains("quest_enhance_minimum_tasks") || q.getInt("quest_enhance_minimum_tasks") == tasks.size())
                        && task.getString("criterion").isEmpty()) requiresWarpFlight = true;
                    advancementRefs.add(a);
                    milestones++;
                }
                case "observation" -> {
                    observation(task, n);
                    observed.add(task.getString("to_observe").replace("{}", ""));
                }
                case "checkmark" -> {
                    require(home || market, "Unexpected checkmark with rewards " + n);
                    checkmarks++;
                }
                case "dimension" -> {
                    require(home && task.getString("dimension").equals("minecraft:overworld") && graph.get(n).isEmpty(),
                        "Expected an independent Overworld arrival on the welcome page " + n);
                    arrivals++;
                }
                default -> throw new IllegalStateException("Review new task type " + task.getString("type"));
            }
        }
        require(observed.containsAll(models), "Model hint without matching required observation " + n);
        for (Tag t : tasks) {
            var task = (CompoundTag)t;
            if (task.getString("type").equals("item") && observed.contains(task.getCompound("item").getString("id")))
                require(task.getBoolean("optional_task"), "Mandatory model would block observation " + n);
        }
        questRewards(q, n, group, tasks, market);
    }
    static void image(Path game, CompoundTag image, String chapter) {
        String code = id(image), texture = image.getString("image");
        require(texture.matches("[a-z0-9_]+:textures/quests/[a-z0-9_/-]+\\.png") &&
            Files.isRegularFile(game.resolve("kubejs/assets").resolve(texture.replace(':', '/'))), "Missing quest image " + texture);
        for (String axis : List.of("width", "height"))
            require(Double.isFinite(image.getDouble(axis)) && image.getDouble(axis) > 0, "Invalid image " + axis + " " + code);
        String label = "image." + code + ".title";
        optionalTitle(label);
        if (image.getBoolean("text_on_image")) require(!locale.getString(label).isBlank(), "Missing image text " + code);
        if (image.contains("click_action")) {
            String action = image.getString("click_action");
            require(action.matches("open_quest:[0-7][0-9A-F]{15}"), "Invalid page button " + code);
            String target = action.substring("open_quest:".length());
            require(!target.equals(chapter) && navigation.get(chapter).add(target), "Duplicate or self-link " + code);
            if (locale.contains(label)) {
                require(locale.getString(label).equals(locale.getString("chapter." + target + ".title")), "Incorrect destination label " + code);
                require(enLocale.getString(label).equals(enLocale.getString("chapter." + target + ".title")), "Incorrect English destination label " + code);
            }
        }
        images++;
    }
    static String endpoint(String value, Set<String> local) {
        require(value.matches("[ql]:[0-9a-f]{1,16}"), "Invalid Quest Enhance reference " + value);
        String code = "%016X".formatted(Long.parseUnsignedLong(value.substring(2), 16));
        require(local.contains(code) && links.containsKey(code) == value.startsWith("l:"), "Invalid local reference " + value);
        return links.getOrDefault(code, code);
    }
    static final List<Runnable> edgeChecks = new ArrayList<>();
    static void hiddenLines(CompoundTag ch, Set<String> local) {
        var seen = new HashSet<String>();
        for (Tag tag : ch.getList("quest_enhance_hidden_dependency_lines", Tag.TAG_COMPOUND)) {
            var line = (CompoundTag)tag;
            String source = endpoint(line.getString("source"), local);
            String dep = endpoint(line.getString("dependency"), local);
            require(graph.containsKey(source) && graph.get(source).contains(dep) && seen.add(source + dep),
                "Missing or duplicate hidden edge " + dep + " -> " + source);
            require(line.getBoolean("reveal_on_hover"), "Hidden edge should show on hover " + source);
            hidden++;
        }
    }
    static void chapter(Path game, Path file) throws IOException {
        var ch = read(file);
        require(!ch.getBoolean("always_invisible") && !ch.getBoolean("default_repeatable_quest"),
            "Hidden or repeatable chapter would change reward behavior " + file);
        String group = ch.getString("group");
        boolean home = group.isEmpty();
        require(!ch.contains("group") || ch.contains("group", Tag.TAG_STRING), "Invalid group in " + file);
        require(home || orders.containsKey(group), "Unknown group " + group + " in " + file);
        String chapter = id(ch), name = title("chapter." + chapter);
        String filename = ch.getString("filename");
        require(GUIDE_PAGES.contains(filename) == group.equals(GUIDES), "Wrong guide group " + name);
        if (filename.equals("ctc_02_energy_map")) require(chapter.equals("47C102486A20C500"), "Power map ID changed");
        require(chapters.putIfAbsent(name, chapter) == null, "Duplicate chapter " + name);
        require(home == HOME.equals(name), "Wrong group for " + name);
        require(ch.contains("order_index", Tag.TAG_INT), "Missing chapter order for " + name);
        int index = ch.getInt("order_index");
        require(home ? index == 0 : index >= 0 && orders.get(group).add(index), "Invalid or duplicate chapter order for " + name);
        require(file.getFileName().toString().equals(ch.getString("filename") + ".snbt"), "Mismatched filename " + file);
        textLines("chapter." + chapter + ".chapter_subtitle");
        item(ch.getCompound("icon"));
        String badge = ch.getCompound("icon").getCompound("components").getString("ftbquests:icon");
        String keyName = filename.replaceFirst("^ctc_(?:[0-9]{2}_)?", "");
        require(badge.equals("crust_to_cosmos:textures/quests/sidebar/" + keyName + ".png")
            && Files.isRegularFile(game.resolve("kubejs/assets").resolve(badge.replace(':', '/'))), "Wrong sidebar badge " + filename);
        navigation.put(chapter, new HashSet<>());
        for (Tag tag : ch.getList("images", Tag.TAG_COMPOUND)) image(game, (CompoundTag)tag, chapter);
        var local = new HashSet<String>();
        var positions = new HashSet<String>();
        for (Tag tag : ch.getList("quests", Tag.TAG_COMPOUND)) {
            var q = (CompoundTag)tag;
            quest(q, group, filename.equals("ctc_04_market"));
            position(q, positions);
            local.add(q.getString("id"));
        }
        if (filename.equals("ctc_04_market"))
            require(local.containsAll(MARKET_READING) && local.contains(SHOP_BLOCK), "Missing shop quest or reading guide");
        var focus = ch.getString("autofocus_id");
        require(!local.isEmpty() && (focus.isEmpty() || local.contains(focus)), "Unknown focus " + focus);
        var external = new TreeSet<String>();
        for (String code : local) external.addAll(graph.get(code));
        external.removeAll(local);
        for (Tag tag : ch.getList("quest_links", Tag.TAG_COMPOUND)) {
            var link = (CompoundTag)tag;
            String key = id(link), target = link.getString("linked_quest");
            require(external.remove(target), "Unused or duplicate link on " + name + " " + target);
            local.add(key);
            links.put(key, target);
            position(link, positions);
        }
        require(external.isEmpty(), "Missing cross-chapter links on " + name + " " + external);
        edgeChecks.add(() -> hiddenLines(ch, local)); // Links can reference later chapters.
    }
    static void checkNavigation() {
        require(chapters.containsKey(HOME), "Missing welcome page " + HOME);
        orders.forEach((group, indices) -> require(!indices.isEmpty() && Collections.max(indices) == indices.size() - 1,
            "Empty group or non-contiguous chapter order " + group + " " + indices));
        String front = chapters.get(HOME);
        Set<String> destinations = new TreeSet<>(chapters.values());
        destinations.remove(front);
        require(navigation.get(front).equals(destinations), "Check front page buttons " + navigation.get(front));
        for (String page : destinations) require(navigation.get(page).contains(front), "Check return link " + page);
        navigation.forEach((page, targets) -> require(chapters.values().containsAll(targets), "Unknown navigation target on " + page));
        links.forEach((id, target) -> require(graph.containsKey(target), "Broken quest link " + id + " -> " + target));
        edgeChecks.forEach(Runnable::run);
        require(arrivals == 1, "Expected one Overworld arrival");
    }
    static void visit(String n, Set<String> done, LinkedHashSet<String> stack) {
        visit(graph, n, done, stack);
    }
    static void visit(Map<String, List<String>> edges, String n, Set<String> done, LinkedHashSet<String> stack) {
        if (done.contains(n)) return;
        require(edges.containsKey(n), "Unknown dependency " + n);
        require(stack.add(n), "Cycle " + stack + " -> " + n);
        for (String dep : edges.get(n)) visit(edges, dep, done, stack);
        stack.remove(n);
        done.add(n);
    }
    static int checkRoutes() {
        var visited = new HashSet<String>();
        var isolated = new TreeSet<String>();
        for (String n : graph.keySet()) {
            visit(n, visited, new LinkedHashSet<>());
            if (graph.get(n).isEmpty() && !questGroups.get(n).isEmpty()) isolated.add(n);
        }
        graph.values().forEach(isolated::removeAll);
        // Earlier standalone tools and free shop reading are intentionally independent.
        isolated.removeIf(n -> GUIDES.equals(questGroups.get(n)) && n.startsWith("47C104"));
        int count = isolated.size();
        isolated.removeIf(n -> (GROUND.equals(questGroups.get(n)) || GUIDES.equals(questGroups.get(n)) && n.startsWith("47C101"))
            && !mandatory.contains(n));
        standaloneGround = count - isolated.size();
        require(isolated.isEmpty(), "Isolated quests " + isolated);
        require(GROUND.equals(questGroups.get(GROUND_EXIT)) && mandatory.contains(GROUND_EXIT),
            "Missing mandatory ground exit " + GROUND_EXIT);
        require(SPACE.equals(questGroups.get(FINAL_EXIT)), "Missing final exit " + FINAL_EXIT);
        require(mandatory.stream().anyMatch(n -> LAUNCH.equals(questGroups.get(n))), "No mandatory launch quest");
        require(LAUNCH.equals(questGroups.get(LAUNCH_EXIT)) && mandatory.contains(LAUNCH_EXIT), "Missing return from Luna");
        for (var entry : questGroups.entrySet()) {
            String n = entry.getKey();
            if (!entry.getValue().equals(GUIDES)) continue;
            var gates = new TreeSet<String>();
            visit(n, gates, new LinkedHashSet<>());
            if (n.startsWith("47C102")) require(gates.contains(GROUND_EXIT), "Early launch guide reward " + n);
            if (n.startsWith("47C103")) require(gates.contains(LAUNCH_EXIT), "Early deep-space guide reward " + n);
        }
        var path = new TreeSet<String>();
        visit(FINAL_EXIT, path, new LinkedHashSet<>());
        if (!path.equals(mandatory)) {
            var outside = new TreeSet<>(mandatory);
            outside.removeAll(path);
            path.removeAll(mandatory);
            throw new IllegalStateException("Not connected to " + FINAL_EXIT + " " + outside + ", optional quests on main path " + path);
        }
        // Other ground branches may feed the launch directly, after the control unit.
        var ground = new TreeSet<String>();
        visit(GROUND_EXIT, ground, new LinkedHashSet<>());
        ground.removeIf(n -> questGroups.get(n).isEmpty());
        for (String n : ground) require(GROUND.equals(questGroups.get(n)), "Late-stage prerequisite for ground exit " + n);
        return ground.size();
    }
    static void checkItems(Path kubejs) throws IOException {
        String script = Files.readString(kubejs.resolve("startup_scripts/main.js"));
        for (String it : items) {
            String model = file("assets", "models/item", it);
            if (hasResource(model)) continue;
            if (it.startsWith("crust_to_cosmos:")) {
                String name = it.substring(it.indexOf(':') + 1);
                // main.js declares parts as quoted names in an array or full namespaced IDs.
                require(Pattern.compile("['\"](?:crust_to_cosmos:)?" + Pattern.quote(name) + "['\"]").matcher(script).find(),
                    "Missing custom item declaration " + it);
                require(Files.isRegularFile(kubejs.resolve(model)) ||
                    Files.isRegularFile(kubejs.resolve("assets/crust_to_cosmos/textures/item/" + name + ".png")),
                    "Missing custom item model or texture " + it);
            } else throw new IllegalStateException("Missing item model " + it);
        }
    }
    // IE places formed multiblocks under both main/ and multiblocks/. Other entries
    // in multiblocks/ can be ordinary item criteria, so inspect the actual trigger.
    static void indexFormation(String path, JsonObject criteria) {
        for (var entry : criteria.entrySet()) {
            String trigger = entry.getValue().getAsJsonObject().get("trigger").getAsString();
            if (trigger.equals("immersiveengineering:multiblock_formed") || trigger.equals("immersivegeology:multiblock_formed"))
                formationFiles.add(path);
        }
    }
    static void indexJar(Path p, Path replacement) throws IOException {
        try (var jar = new ZipFile(p.toFile())) {
            boolean selected = p.equals(replacement);
            boolean isCompanion = jar.getEntry("com/xnfu/crust_to_cosmos/CrustToCosmosCompanion.class") != null;
            require(!selected || isCompanion, "Not a Crust to Cosmos companion JAR: " + p);
            if (isCompanion) {
                if (replacement != null && !selected) {
                    System.out.println("Skipped installed companion: " + p);
                    return;
                }
                require(companion == null, "Multiple companion JARs in resource index: " + companion + " and " + p);
                var entry = jar.getEntry("META-INF/neoforge.mods.toml");
                require(entry != null, "No NeoForge metadata in " + p);
                String mod;
                try (var input = jar.getInputStream(entry)) {
                    mod = new String(input.readAllBytes(), StandardCharsets.UTF_8);
                }
                var version = Pattern.compile("(?m)^\\s*version\\s*=\\s*\"([^\"]+)\"").matcher(mod);
                require(Pattern.compile("(?m)^\\s*modId\\s*=\\s*\"crust_to_cosmos\"").matcher(mod).find()
                    && version.find() && p.getFileName().toString().equals("crust_to_cosmos-" + version.group(1) + ".jar"),
                    "Companion mod ID, internal version or filename mismatch: " + p);
                companion = version.group(1);
                System.out.println("Companion " + companion + (selected ? " (override): " : " (installed): ") + p);
            }
            economy |= jar.getEntry("dev/ftb/mods/ftbeconomy/FTBEconomy.class") != null;
            economyProvider |= jar.getEntry("dev/ftb/mods/ftbxmodcompat/generic/currency/FTBEconomyProvider.class") != null;
            var entries = jar.entries();
            while (entries.hasMoreElements()) {
                var entry = entries.nextElement();
                String path = entry.getName();
                if (!path.endsWith(".json")) continue;
                if (path.contains("/advancement/") || path.contains("/tags/item/") ||
                    path.contains("/models/item/") || path.contains("/blockstates/")) resources.add(path);
                if (!path.startsWith("data/immersiveengineering/advancement/") &&
                    !path.startsWith("data/immersivegeology/advancement/")) continue;
                try (var reader = new InputStreamReader(jar.getInputStream(entry), StandardCharsets.UTF_8)) {
                    indexFormation(path, JsonParser.parseReader(reader).getAsJsonObject().getAsJsonObject("criteria"));
                }
            }
        }
    }
    static void checkAdvancement(Path p, String path, Map<String, Path> prerequisites) throws IOException {
        var json = JsonParser.parseString(Files.readString(p)).getAsJsonObject();
        var criteria = json.getAsJsonObject("criteria");
        require(criteria != null && !criteria.isEmpty(), "No criteria in " + p);
        indexFormation(path, criteria);
        if (json.has("requirements")) {
            var required = new TreeSet<String>();
            for (var row : json.getAsJsonArray("requirements")) {
                require(!row.getAsJsonArray().isEmpty(), "Empty requirement in " + p);
                for (var key : row.getAsJsonArray()) required.add(key.getAsString());
            }
            require(required.equals(criteria.keySet()), "Mismatched requirements " + required + " in " + p);
        }
        for (String key : criteria.keySet()) {
            JsonObject obj = criteria.getAsJsonObject(key);
            for (String field : List.of("conditions", "player", "type_specific", "advancements")) {
                if (!obj.has(field) || !obj.get(field).isJsonObject()) {
                    obj = null;
                    break;
                }
                obj = obj.getAsJsonObject(field);
            }
            if (obj != null) for (String ref : obj.keySet()) prerequisites.put(ref, p);
        }
    }
    static void loadAdvancements(Path kubejs) throws IOException {
        var prerequisites = new TreeMap<String, Path>();
        try (var namespaces = Files.newDirectoryStream(kubejs.resolve("data"))) {
            for (Path namespace : namespaces) {
                Path root = namespace.resolve("advancement");
                if (!Files.isDirectory(root)) continue;
                try (var files = Files.walk(root)) {
                    for (Path p : files.filter(path -> path.toString().endsWith(".json")).toList()) {
                        String path = kubejs.relativize(p).toString().replace('\\', '/');
                        checkAdvancement(p, path, prerequisites);
                        resources.add(path);
                    }
                }
            }
        }
        prerequisites.forEach((ref, path) -> require(ref.matches(RESOURCE_ID) && hasResource(file("data", "advancement", ref)),
            "Unknown advancement prerequisite " + ref + " in " + path));
    }
    static Set<CompoundTag> normalizedTasks(CompoundTag quest) {
        var result = new HashSet<CompoundTag>();
        for (Tag entry : quest.getList("tasks", Tag.TAG_COMPOUND)) {
            var task = ((CompoundTag)entry).copy();
            // FTBQ omits default stack counts when writing a book back to disk.
            if (task.getString("type").equals("item") && task.getLong("count") == 1) task.remove("count");
            // Functional Storage serializes the initial direction/slot on ordinary upgrades.
            var item = task.getCompound("item");
            var components = item.getCompound("components");
            if (!task.contains("match_components") && components.size() == 1 && switch (item.getString("id")) {
                case "functionalstorage:puller_upgrade", "functionalstorage:pusher_upgrade", "functionalstorage:collector_upgrade"
                    -> components.getString("functionalstorage:direction").equals("north");
                case "functionalstorage:redstone_upgrade"
                    -> components.contains("functionalstorage:slot", Tag.TAG_INT) && components.getInt("functionalstorage:slot") == 0;
                default -> false;
            }) item.remove("components");
            result.add(task);
        }
        return result;
    }
    // Opt-in, one-way migration. No allowance for another parent, reordering or partial migration.
    record GateChange(List<String> before, List<String> after) {}
    static final Map<String, GateChange> FLOW_CHANGES = Map.of(
        "47C1034E5D826900", new GateChange(List.of("47C102AC47A38200"),                // orbital_dilithium
            List.of(LAUNCH_EXIT, "47C1022F351BFE00")),
        "47C1036F8CA94A00", new GateChange(List.of("47C102DAEA882100", "47C1035C8534D200"), // quantum_sing
            List.of("47C102AD6CE0DD00", "47C1035C8534D200")),
        "47C1038AEEA8A700", new GateChange(List.of("47C1036F8CA94A00"),                // quantum_shard
            List.of("47C1036F8CA94A00", "47C102DAEA882100"))
    );
    static String start(int i) { return "47C1010000060" + i + "00"; }
    static final Map<String, GateChange> START_GATES = Map.of(
        start(2), new GateChange(List.of(start(1)), List.of(start(0))),
        start(4), new GateChange(List.of(start(2), start(3)), List.of(start(1), start(3))),
        start(7), new GateChange(List.of(start(6)), List.of(start(2), start(3))),
        start(8), new GateChange(List.of(start(6)), List.of(start(2), start(3))));
    record ItemChange(String before, String after) {}
    static final Map<String, ItemChange> START_ITEMS = Map.of(
        start(2), new ItemChange("flint_pieces", "crust_to_cosmos:flint_shard"),
        start(4), new ItemChange("flint_knife", "farmersdelight:flint_knife"),
        start(5), new ItemChange("grass_pieces", "minecraft:packed_mud"),
        start(6), new ItemChange("grass_fiber", "minecraft:mud_bricks"),
        start(7), new ItemChange("flint_axe", "crust_to_cosmos:flint_axe"),
        start(8), new ItemChange("flint_pickaxe", "crust_to_cosmos:flint_pickaxe"));
    static void migrateStart(String n, CompoundTag old) {
        var change = START_ITEMS.get(n);
        if (change == null) return;
        var stack = old.getList("tasks", Tag.TAG_COMPOUND).getCompound(0).getCompound("item");
        if (stack.getString("id").equals("flint_tools_reworked:" + change.before()))
            stack.putString("id", change.after());
    }
    static void checkFlow(Map<String, List<String>> prior) {
        prior.putIfAbsent(ZOOM, List.of());
        require(prior.keySet().equals(graph.keySet()), "Quest set changed");
        var changes = new TreeMap<String, GateChange>();
        prior.forEach((q, old) -> {
            if (!old.equals(graph.get(q))) changes.put(q, new GateChange(old, graph.get(q)));
        });
        require(changes.equals(FLOW_CHANGES), "Unexpected dependency migration " + changes);
        var stops = List.of(GROUND_EXIT, "47C102FF8E059500", LAUNCH_EXIT, FINAL_EXIT);
        var counts = new ArrayList<Integer>();
        for (String stop : stops) {
            var before = new TreeSet<String>();
            var after = new TreeSet<String>();
            visit(prior, stop, before, new LinkedHashSet<>());
            visit(stop, after, new LinkedHashSet<>());
            require(before.equals(after), "Changed prerequisites of " + stop);
            counts.add(after.size());
        }
        require(counts.equals(List.of(89, 221, 225, 491)), "Unexpected milestone sizes " + counts);
        System.out.println("Quest flow: 3 exact gate changes, identical milestone sets " + counts);
    }
    // Also accepts chapters written back by FTBQ (field and whitespace order may differ).
    static void checkSupplyGates(Map<String, List<String>> edges) {
        // A completed but unclaimed quest can use its new table. Check the real
        // pre-migration edges as well as the new ones, before normalizing changes.
        var gates = new HashMap<String, String>();
        for (var entry : quests.entrySet()) {
            var q = entry.getValue();
            var tasks = q.getList("tasks", Tag.TAG_COMPOUND);
            for (Tag t : tasks) {
                var task = (CompoundTag)t;
                String item = task.getCompound("item").getString("id");
                if (!prizes.contains(item)) continue;
                require(!task.getBoolean("optional_task") && task.getString("type").equals("item")
                        && (!q.contains("quest_enhance_minimum_tasks")
                            || q.getInt("quest_enhance_minimum_tasks") == tasks.size())
                        && gates.putIfAbsent(item, entry.getKey()) == null,
                        "Ambiguous supply objective " + item);
            }
        }
        for (String n : edges.keySet()) {
            var paid = quests.get(n).getList("rewards", Tag.TAG_COMPOUND);
            if (paid.isEmpty()) continue;
            String code = "%016X".formatted(paid.getCompound(1).getLong("table_id"));
            var before = new HashSet<String>();
            for (String parent : edges.get(n)) visit(edges, parent, before, new LinkedHashSet<>());
            for (String item : tableItems.get(code)) {
                require(!gates.containsKey(item) || before.contains(gates.get(item)),
                    "Premature supply " + item + " on " + n + " before " + gates.get(item));
            }
        }
        System.out.printf("Supply gates: %d prerequisites checked against %d quests%n", gates.size(), edges.size());
    }
    static CompoundTag foodReward(String n) {
        var ration = new CompoundTag();
        ration.putString("id", n.substring(0, 14) + "93");
        ration.putString("type", "random");
        ration.putLong("table_id", Long.parseUnsignedLong(FOOD_TABLE, 16));
        return ration;
    }
    static void checkMigration(Path previous, boolean flow) throws IOException {
        var prior = new TreeMap<String, List<String>>();
        var originalEdges = new TreeMap<String, List<String>>();
        int count = 0, taskIds = 0, rewardIds = 0;
        try (var pages = Files.newDirectoryStream(previous.resolve("chapters"), "*.snbt")) {
            for (Path page : pages) {
                var book = SNBT.readLines(Files.readAllLines(page));
                require(chapters.containsValue(book.getString("id")), "Lost chapter " + page);
                for (Tag tag : book.getList("quests", Tag.TAG_COMPOUND)) {
                    var old = (CompoundTag)tag;
                    String n = old.getString("id");
                    var current = quests.get(n);
                    require(current != null, "Lost quest " + n);
                    var deps = old.getList("dependencies", Tag.TAG_STRING).stream().map(Tag::getAsString).toList();
                    originalEdges.put(n, deps);
                    if (new GateChange(deps, graph.get(n)).equals(START_GATES.get(n))) deps = graph.get(n);
                    require(prior.put(n, deps) == null, "Duplicate previous quest " + n);
                    require((old.getBoolean("optional") == current.getBoolean("optional")
                        || n.matches("47C1010000060[456]00") && current.getBoolean("optional"))
                        && old.getInt("quest_enhance_minimum_tasks") == current.getInt("quest_enhance_minimum_tasks")
                        && (flow || deps.equals(graph.get(n))),
                        "Changed gates " + n);
                    var tasks = normalizedTasks(current);
                    migrateStart(n, old);
                    var previousTasks = normalizedTasks(old);
                    require(tasks.equals(previousTasks), "Changed objective set " + n);
                    taskIds += previousTasks.size();
                    var paid = old.getList("rewards", Tag.TAG_COMPOUND);
                    var now = current.getList("rewards", Tag.TAG_COMPOUND);
                    require(now.size() == 0 || now.size() == 2 || now.size() == 3, "Unexpected current reward slots " + n);
                    if ((paid.size() == 2 || paid.size() == 3) && paid.size() <= now.size()) {
                        var draw = paid.getCompound(1);
                        String table = "%016X".formatted(draw.getLong("table_id"));
                        String next = "%016X".formatted(now.getCompound(1).getLong("table_id"));
                        if (draw.contains("table_id", Tag.TAG_LONG) && table.matches("47C10[123]FFFF[0-9A-F]{3}[123]F0")
                            && table.regionMatches(0, next, 0, 10) && table.substring(13).equals(next.substring(13)))
                            draw.putLong("table_id", now.getCompound(1).getLong("table_id"));
                    }
                    if (paid.size() == 2 && now.size() == 3) {
                        // Previous books predate the ground-only food draw: keep both old slots intact.
                        require(paid.getCompound(0).equals(now.getCompound(0))
                            && paid.getCompound(1).equals(now.getCompound(1))
                            && now.getCompound(2).equals(foodReward(n)), "Changed reward slots " + n);
                    } else require(paid.equals(now), "Changed reward slots " + n);
                    rewardIds += now.size();
                    count++;
                }
            }
        }
        require(count > 0, "Empty comparison book " + previous);
        checkSupplyGates(originalEdges);
        var added = new TreeSet<>(quests.keySet());
        added.removeAll(prior.keySet());
        require(Set.of(ZOOM).containsAll(added), "Unexpected new quests " + added);
        if (flow) checkFlow(prior);
        System.out.printf("Retained: quests=%d tasks=%d rewards=%d%n", count, taskIds, rewardIds);
    }
    public static void main(String[] args) throws Exception {
        Path game = Path.of(args[0]), dir = args.length > 2 ? Path.of(args[2]) : game.resolve("config/ftbquests/quests");
        Path replacement = args.length > 1 && !args[1].equals("-") ? Path.of(args[1]).toRealPath() : null;
        if (replacement != null) indexJar(replacement, replacement);
        try (var jars = Files.newDirectoryStream(game.resolve("mods"), "*.jar")) {
            for (Path p : jars) {
                if (replacement == null || !Files.isSameFile(p, replacement)) indexJar(p, replacement);
            }
        }
        require(companion != null, "Missing Crust to Cosmos companion JAR");
        require(economy && economyProvider, "Missing FTB Economy or FTB XMod Compat currency provider");
        Path config = game.resolve("config/ftbxmodcompat.snbt");
        if (Files.isRegularFile(config)) {
            var compat = read(config);
            require(!compat.contains("currency_selector") || Set.of("default", "ftb_economy").contains(compat.getString("currency_selector")),
                "The currency provider must select FTB Economy");
        }
        loadAdvancements(game.resolve("kubejs"));
        var data = read(dir.resolve("data.snbt"));
        require(data.getInt("version") == 13 && !data.getBoolean("default_consume_items"), "Review schema or default consumption");
        require(data.contains("default_reward_team", Tag.TAG_BYTE) && !data.getBoolean("default_reward_team")
            && !data.contains("default_reward_team_by_type") && data.getString("default_autoclaim_rewards").equals("disabled")
            && !data.getBoolean("suppress_all_autoclaiming"), "Expected personal rewards with manual Claim All enabled");
        require("en_us".equals(data.getString("fallback_locale")), "Expected en_us fallback locale");
        locale = read(dir.resolve("lang/zh_cn.snbt"));
        enLocale = read(dir.resolve("lang/en_us.snbt"));
        zhKjsLang = JsonParser.parseString(Files.readString(game.resolve("kubejs/assets/crust_to_cosmos/lang/zh_cn.json"))).getAsJsonObject();
        enKjsLang = JsonParser.parseString(Files.readString(game.resolve("kubejs/assets/crust_to_cosmos/lang/en_us.json"))).getAsJsonObject();
        Path tableDir = dir.resolve("reward_tables");
        require(Files.isDirectory(tableDir), "Missing reward_tables, regenerate the campaign");
        try (var pools = Files.newDirectoryStream(tableDir, "*.snbt")) {
            for (Path pool : pools) rewardTable(pool, read(pool));
        }
        int order = 0;
        for (var entry : tableOrder.entrySet())
            require(entry.getValue() == order++, "Wrong table order for " + entry.getKey());
        item(data.getCompound("icon"));
        var groups = new ArrayList<String>();
        for (Tag g : read(dir.resolve("chapter_groups.snbt")).getList("chapter_groups", Tag.TAG_COMPOUND)) {
            String key = id((CompoundTag)g);
            groups.add(key);
            orders.put(key, new TreeSet<>());
            require(title("chapter_group." + key).equals(GROUP_NAMES.get(key)), "Unexpected group " + key);
        }
        require(groups.equals(List.of(GUIDES, GROUND, LAUNCH, SPACE)), "Unexpected group order " + groups);
        try (var pages = Files.newDirectoryStream(dir.resolve("chapters"), "*.snbt")) {
            for (Path file : pages) chapter(game, file);
        }
        require(quests.containsKey(ZOOM), "Missing zoom guide");
        require(usedTables.equals(tables), "Unused reward table(s), referenced: " + usedTables);
        checkNavigation();
        int ground = checkRoutes();
        checkSupplyGates(graph);
        require(coins == 21124 && supplyDraws == 1665 && foodDraws == 419 && rewards == 3749
            && tables.size() == 221 && prizes.size() == 56 && foodPrizes.equals(FOOD_ITEMS),
            "Unexpected reward totals: coins=" + coins + " supplyDraws=" + supplyDraws + " foodDraws=" + foodDraws
                + " rewards=" + rewards + " tables=" + tables.size() + " supplies=" + prizes.size());
        for (String a : LAUNCH_OBJECTIVES) require(advancementRefs.contains(a), "Missing launch objective " + a);
        require(requiresWarpFlight, "Final route does not require station warp flight " + WARP_FLIGHT);
        var unused = new TreeSet<>(locale.getAllKeys());
        unused.removeAll(translated);
        require(unused.isEmpty(), "Unused locale keys " + unused);
        checkEnglishLocale();
        if (args.length > 3) checkMigration(Path.of(args[3]),
            args.length == 5 && args[4].equals("--quest-flow-migration"));
        checkItems(game.resolve("kubejs"));
        System.out.printf("OK: files=%d quests=%d main=%d objectives=%d advancements=%d rewards=%d uniqueIDs=%d itemRefs=%d%n",
            files, graph.size(), mandatory.size(), objectives, milestones, rewards, ids.size(), items.size());
        System.out.printf("Stages=%d groups=%d groundExitClosure=%d exit=%s optional=%d standaloneGround=%d observations=%d modelHints=%d checkmarks=%d arrivals=%d%n",
            groups.size()-1, groups.size(), ground, FINAL_EXIT, graph.size() - mandatory.size(), standaloneGround, observations, modelHints, checkmarks, arrivals);
        System.out.printf("Pages=%d images=%d links=%d curves=%d hoverEdges=%d choices=%d%n",
            chapters.size(), images, links.size(), curves, hidden, choices);
        System.out.printf("FTB Economy coins=%d rewards=%d supplyDraws=%d foodDraws=%d tables=%d uniqueSupplies=%d uniqueFoods=%d%n",
            coins, rewards, supplyDraws, foodDraws, tables.size(), prizes.size(), foodPrizes.size());
    }
}
