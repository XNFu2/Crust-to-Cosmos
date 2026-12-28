// priority: 2000
// Crust to Cosmos 专属配方基础工具库（输入/输出规范化解析 + 确定性默认配方 ID 控制器）
// 可被同目录后续扩展的配方模块脚本复用

/** @type {CTCRecipeHelper} */
let _ctcRecipeHelper = {
    /**
     * 展平单值或嵌套数组（过滤 null/undefined）
     * @param {any} value
     * @returns {any[]}
     */
    flatten(value) {
        if (value === undefined || value === null) return [];
        if (!Array.isArray(value)) return [value];
        let out = [];
        for (let i = 0; i < value.length; i++) {
            let item = value[i];
            if (item === undefined || item === null) continue;
            if (Array.isArray(item)) {
                let nested = this.flatten(item);
                for (let j = 0; j < nested.length; j++) out.push(nested[j]);
            } else {
                out.push(item);
            }
        }
        return out;
    },

    /**
     * 解析概率值，支持 `0.5` 或 `"50%"`
     * @param {string | number} raw
     * @returns {number}
     */
    parseChance(raw) {
        if (typeof raw === 'number') return raw;
        let text = String(raw).trim();
        if (text.endsWith('%')) {
            return Number(text.slice(0, -1).trim()) / 100.0;
        }
        return Number(text);
    },

    /**
     * 解析 RGB 颜色，支持 `0x34DCFF` 或 `"#34DCFF"` / `"34DCFF"`
     * @param {CTCColor} color
     * @returns {number}
     */
    parseColor(color) {
        if (typeof color === 'number') {
            return color & 0xFFFFFF;
        }
        let hex = String(color).trim().replace(/^#/, '').replace(/^0x/i, '');
        let parsed = parseInt(hex, 16);
        if (isNaN(parsed)) {
            throw new Error(`[CTCRecipes] 无效的颜色值: ${color}`);
        }
        return parsed & 0xFFFFFF;
    },

    /**
     * 规范化物品输入 -> SizedIngredient.FLAT_CODEC JSON
     * @param {CTCItemInput} entry
     */
    parseItemInput(entry) {
        if (typeof entry === 'string') {
            let text = entry.trim();
            let count = 1;
            let countMatch = text.match(/^(\d+)\s*x\s+(.+)$/i);
            if (countMatch) {
                count = parseInt(countMatch[1], 10);
                text = countMatch[2].trim();
            }
            if (text.startsWith('#')) {
                return { tag: text.slice(1), count: count };
            }
            return { item: text, count: count };
        }
        if (entry && typeof entry === 'object') {
            let count = entry.count !== undefined ? entry.count : 1;
            if ('tag' in entry && entry.tag) {
                return { tag: String(entry.tag).replace(/^#/, ''), count: count };
            }
            if ('item' in entry && entry.item) {
                return { item: String(entry.item), count: count };
            }
        }
        throw new Error(`[CTCRecipes] 无效的物品输入: ${JSON.stringify(entry)}`);
    },

    /**
     * 规范化流体输入 -> SizedFluidIngredient.FLAT_CODEC JSON
     * @param {CTCFluidInput} entry
     */
    parseFluidInput(entry) {
        if (typeof entry === 'string') {
            let text = entry.trim();
            let amount = 1000;
            let amountMatch = text.match(/^(\d+)\s*x\s+(.+)$/i);
            if (amountMatch) {
                amount = parseInt(amountMatch[1], 10);
                text = amountMatch[2].trim();
            }
            if (text.startsWith('#')) {
                return { tag: text.slice(1), amount: amount };
            }
            return { fluid: text, amount: amount };
        }
        if (entry && typeof entry === 'object') {
            let amount = entry.amount !== undefined ? entry.amount : 1000;
            if ('tag' in entry && entry.tag) {
                return { tag: String(entry.tag).replace(/^#/, ''), amount: amount };
            }
            if ('fluid' in entry && entry.fluid) {
                return { fluid: String(entry.fluid), amount: amount };
            }
        }
        throw new Error(`[CTCRecipes] 无效的流体输入: ${JSON.stringify(entry)}`);
    },

    /**
     * 规范化 Mekanism 化学品输入 -> ChemicalStackIngredient.CODEC JSON
     * @param {CTCChemicalInput} entry
     */
    parseChemicalInput(entry) {
        if (typeof entry === 'string') {
            let text = entry.trim();
            let amount = 1000;
            let amountMatch = text.match(/^(\d+)\s*x\s+(.+)$/i);
            if (amountMatch) {
                amount = parseInt(amountMatch[1], 10);
                text = amountMatch[2].trim();
            }
            if (text.startsWith('#')) {
                return { tag: text.slice(1), amount: amount };
            }
            return { chemical: text, amount: amount };
        }
        if (entry && typeof entry === 'object') {
            let amount = entry.amount !== undefined ? entry.amount : 1000;
            if ('tag' in entry && entry.tag) {
                return { tag: String(entry.tag).replace(/^#/, ''), amount: amount };
            }
            if ('chemical' in entry && entry.chemical) {
                return { chemical: String(entry.chemical), amount: amount };
            }
        }
        throw new Error(`[CTCRecipes] 无效的化学品输入: ${JSON.stringify(entry)}`);
    },

    /**
     * 应用第 2 参数 count（支持固定整数 `2`、数组 `[1, 2]` 或区间字符串 `'1-2'`）
     * @param {any} parsed
     * @param {CTCCount | undefined} count
     */
    applyItemCount(parsed, count) {
        if (count === undefined || count === null) return parsed;
        if (typeof count === 'number') {
            parsed.item.count = count;
            delete parsed.min_count;
            delete parsed.max_count;
            return parsed;
        }
        if (Array.isArray(count)) {
            let min = parseInt(count[0], 10);
            let max = parseInt(count[1] !== undefined ? count[1] : count[0], 10);
            if (min > 0) parsed.min_count = min;
            if (max > 0) parsed.max_count = max;
            return parsed;
        }
        if (typeof count === 'string') {
            let m = count.trim().match(/^(\d+)\s*-\s*(\d+)$/);
            if (m) {
                parsed.min_count = parseInt(m[1], 10);
                parsed.max_count = parseInt(m[2], 10);
                return parsed;
            }
            let n = parseInt(count.trim(), 10);
            if (!isNaN(n) && n > 0) {
                parsed.item.count = n;
                delete parsed.min_count;
                delete parsed.max_count;
                return parsed;
            }
        }
        throw new Error(`[CTCRecipes] 无效的数量/区间参数: ${JSON.stringify(count)}`);
    },

    /**
     * 规范化概率物品输出 -> ChancedItemOutput.CODEC JSON
     * @param {CTCItemOutput} entry
     * @param {number} [chanceOverride]
     * @param {CTCCount} [countOverride]
     */
    parseItemOutput(entry, chanceOverride, countOverride) {
        let result;
        if (typeof entry === 'string') {
            let text = entry.trim();
            let chance = 1.0;
            let chanceMatch = text.match(/^(.+?)\s*@\s*([0-9.]+%?)$/);
            if (chanceMatch) {
                text = chanceMatch[1].trim();
                chance = this.parseChance(chanceMatch[2]);
            }
            if (chanceOverride !== undefined) chance = chanceOverride;

            let count = 1;
            let minCount = 0;
            let maxCount = 0;

            let rangeMatch = text.match(/^(\d+)\s*-\s*(\d+)\s*x\s+(.+)$/i);
            if (rangeMatch) {
                minCount = parseInt(rangeMatch[1], 10);
                maxCount = parseInt(rangeMatch[2], 10);
                text = rangeMatch[3].trim();
            } else {
                let countMatch = text.match(/^(\d+)\s*x\s+(.+)$/i);
                if (countMatch) {
                    count = parseInt(countMatch[1], 10);
                    text = countMatch[2].trim();
                }
            }

            result = {
                item: { id: text, count: count },
                chance: chance
            };
            if (minCount > 0) result.min_count = minCount;
            if (maxCount > 0) result.max_count = maxCount;
            return this.applyItemCount(result, countOverride);
        }

        if (entry && typeof entry === 'object' && entry.item) {
            let stack;
            if (typeof entry.item === 'string') {
                stack = {
                    id: entry.item,
                    count: entry.count !== undefined ? entry.count : 1
                };
                if (entry.components !== undefined) {
                    stack.components = entry.components;
                }
            } else {
                stack = {
                    id: entry.item.id,
                    count: entry.item.count !== undefined ? entry.item.count : (entry.count !== undefined ? entry.count : 1)
                };
                if (entry.item.components !== undefined) {
                    stack.components = entry.item.components;
                } else if (entry.components !== undefined) {
                    stack.components = entry.components;
                }
            }

            result = {
                item: stack,
                chance: chanceOverride !== undefined ? chanceOverride : (entry.chance !== undefined ? entry.chance : 1.0)
            };
            let minCount = entry.min !== undefined ? entry.min : entry.min_count;
            let maxCount = entry.max !== undefined ? entry.max : entry.max_count;
            if (minCount !== undefined && minCount > 0) result.min_count = minCount;
            if (maxCount !== undefined && maxCount > 0) result.max_count = maxCount;
            return this.applyItemCount(result, countOverride);
        }

        throw new Error(`[CTCRecipes] 无效的物品输出: ${JSON.stringify(entry)}`);
    },

    /**
     * 规范化概率流体输出 -> ChancedFluidOutput.CODEC JSON
     * @param {CTCFluidOutput} entry
     * @param {number} [chanceOverride]
     */
    parseFluidOutput(entry, chanceOverride) {
        if (typeof entry === 'string') {
            let text = entry.trim();
            let chance = 1.0;
            let chanceMatch = text.match(/^(.+?)\s*@\s*([0-9.]+%?)$/);
            if (chanceMatch) {
                text = chanceMatch[1].trim();
                chance = this.parseChance(chanceMatch[2]);
            }
            if (chanceOverride !== undefined) chance = chanceOverride;

            let amount = 1000;
            let amountMatch = text.match(/^(\d+)\s*x\s+(.+)$/i);
            if (amountMatch) {
                amount = parseInt(amountMatch[1], 10);
                text = amountMatch[2].trim();
            }

            return {
                fluid: { id: text, amount: amount },
                chance: chance
            };
        }

        if (entry && typeof entry === 'object' && entry.fluid) {
            let stack;
            if (typeof entry.fluid === 'string') {
                stack = {
                    id: entry.fluid,
                    amount: entry.amount !== undefined ? entry.amount : 1000
                };
                if (entry.components !== undefined) {
                    stack.components = entry.components;
                }
            } else {
                stack = {
                    id: entry.fluid.id,
                    amount: entry.fluid.amount !== undefined ? entry.fluid.amount : (entry.amount !== undefined ? entry.amount : 1000)
                };
                if (entry.fluid.components !== undefined) {
                    stack.components = entry.fluid.components;
                } else if (entry.components !== undefined) {
                    stack.components = entry.components;
                }
            }

            return {
                fluid: stack,
                chance: chanceOverride !== undefined ? chanceOverride : (entry.chance !== undefined ? entry.chance : 1.0)
            };
        }

        throw new Error(`[CTCRecipes] 无效的流体输出: ${JSON.stringify(entry)}`);
    },

    /**
     * 规范化概率化学品输出 -> ChancedChemicalOutput.CODEC JSON
     * @param {CTCChemicalOutput} entry
     * @param {number} [chanceOverride]
     */
    parseChemicalOutput(entry, chanceOverride) {
        if (typeof entry === 'string') {
            let text = entry.trim();
            let chance = 1.0;
            let chanceMatch = text.match(/^(.+?)\s*@\s*([0-9.]+%?)$/);
            if (chanceMatch) {
                text = chanceMatch[1].trim();
                chance = this.parseChance(chanceMatch[2]);
            }
            if (chanceOverride !== undefined) chance = chanceOverride;

            let amount = 1000;
            let amountMatch = text.match(/^(\d+)\s*x\s+(.+)$/i);
            if (amountMatch) {
                amount = parseInt(amountMatch[1], 10);
                text = amountMatch[2].trim();
            }

            return {
                chemical: { id: text, amount: amount },
                chance: chance
            };
        }

        if (entry && typeof entry === 'object' && entry.chemical) {
            let stack;
            if (typeof entry.chemical === 'string') {
                stack = {
                    id: entry.chemical,
                    amount: entry.amount !== undefined ? entry.amount : 1000
                };
            } else {
                stack = {
                    id: entry.chemical.id,
                    amount: entry.chemical.amount !== undefined ? entry.chemical.amount : (entry.amount !== undefined ? entry.amount : 1000)
                };
            }

            return {
                chemical: stack,
                chance: chanceOverride !== undefined ? chanceOverride : (entry.chance !== undefined ? entry.chance : 1.0)
            };
        }

        throw new Error(`[CTCRecipes] 无效的化学品输出: ${JSON.stringify(entry)}`);
    },

    /**
     * 规范化普通 Ingredient（不含 count） -> Ingredient JSON
     * @param {string | { item?: string; tag?: string }} entry
     */
    parseIngredient(entry) {
        if (typeof entry === 'string') {
            let text = entry.trim();
            if (text.startsWith('#')) {
                return { tag: text.slice(1) };
            }
            return { item: text };
        }
        if (entry && typeof entry === 'object') {
            if ('tag' in entry && entry.tag) {
                return { tag: String(entry.tag).replace(/^#/, '') };
            }
            if ('item' in entry && entry.item) {
                return { item: String(entry.item) };
            }
        }
        throw new Error(`[CTCRecipes] 无效的配方原料: ${JSON.stringify(entry)}`);
    },

    /**
     * 规范化方块匹配器 -> BlockIngredient JSON
     * @param {CTCBlockInput} entry
     */
    parseBlockInput(entry) {
        if (typeof entry === 'string') {
            let text = entry.trim();
            if (text.startsWith('#')) {
                return { tag: text.slice(1) };
            }
            return { block: text };
        }
        if (entry && typeof entry === 'object') {
            if ('tag' in entry && entry.tag) {
                return { tag: String(entry.tag).replace(/^#/, '') };
            }
            if ('block' in entry && entry.block) {
                return { block: String(entry.block) };
            }
        }
        throw new Error(`[CTCRecipes] 无效的方块输入: ${JSON.stringify(entry)}`);
    },

    /** @type {any} */
    _lastRecipeEvent: null,
    /** @type {Record<string, boolean>} */
    _usedRecipeIds: {},

    /**
     * 将任意 ResourceLocation / Tag ID 清洗为合法且可读的配方路径片段
     * - 省略 `minecraft:` 与 `crust_to_cosmos:` 默认命名空间，其他模组保留前缀（如 `mekanism_oxygen`）
     * - 标签统一加 `tag_` 前缀（如 `#minecraft:leaves` -> `tag_leaves`）
     *
     * @param {string} rawId
     * @param {boolean} [isTag]
     * @returns {string}
     */
    slugId(rawId, isTag) {
        let text = String(rawId || '').trim().toLowerCase();
        if (text.startsWith('#')) {
            isTag = true;
            text = text.slice(1);
        }
        if (text.startsWith('minecraft:')) {
            text = text.slice('minecraft:'.length);
        } else if (text.startsWith('crust_to_cosmos:')) {
            text = text.slice('crust_to_cosmos:'.length);
        }
        let cleaned = text
            .replace(/[^a-z0-9_.-]+/g, '_')
            .replace(/_+/g, '_')
            .replace(/^_+|_+$/g, '');
        if (!cleaned) cleaned = 'unknown';
        return isTag ? 'tag_' + cleaned : cleaned;
    },

    /**
     * 从任意解析后的输入/输出 JSON 对象中提取路径片段
     * @param {any} entry
     * @returns {string | null}
     */
    entrySlug(entry) {
        if (!entry) return null;
        if (typeof entry === 'string') return this.slugId(entry, false);
        if (typeof entry === 'object') {
            if (entry.tag) return this.slugId(entry.tag, true);
            if (entry.item) {
                let itemId = typeof entry.item === 'string' ? entry.item : entry.item.id;
                if (itemId) return this.slugId(itemId, false);
            }
            if (entry.fluid) {
                let fluidId = typeof entry.fluid === 'string' ? entry.fluid : entry.fluid.id;
                if (fluidId) return this.slugId(fluidId, false);
            }
            if (entry.chemical) {
                let chemId = typeof entry.chemical === 'string' ? entry.chemical : entry.chemical.id;
                if (chemId) return this.slugId(chemId, false);
            }
            if (entry.block) return this.slugId(entry.block, false);
            if (entry.id) return this.slugId(entry.id, false);
        }
        return null;
    },

    /**
     * 创建确定性默认配方 ID 控制器：
     * - 同一配方在未显式调用 `.id()` 前，随链式添加输入/输出自动刷新语义化默认 ID；
     * - 按本次 `ServerEvents.recipes` 事件实例自动重名去重（`_2`, `_3`...），每次 `/reload` 自动重置；
     * - 显式调用 `.id(customId)` 后锁定自定义 ID，不再自动覆盖。
     *
     * @param {CTCRecipesEvent} event
     * @param {CTCKubeRecipe} recipe
     * @param {() => string} computeBaseId
     */
    createAutoIdController(event, recipe, computeBaseId) {
        if (this._lastRecipeEvent !== event) {
            this._lastRecipeEvent = event;
            this._usedRecipeIds = {};
        }

        let currentAutoId = null;
        let currentId = null;
        let customLocked = false;
        let helper = this;

        let controller = {
            refresh() {
                if (customLocked) return currentId;
                if (currentAutoId && helper._usedRecipeIds[currentAutoId]) {
                    delete helper._usedRecipeIds[currentAutoId];
                }
                let baseId = computeBaseId();
                let candidate = baseId;
                let suffix = 2;
                while (helper._usedRecipeIds[candidate]) {
                    candidate = baseId + '_' + suffix;
                    suffix++;
                }
                helper._usedRecipeIds[candidate] = true;
                currentAutoId = candidate;
                currentId = candidate;
                recipe.id(candidate);
                return candidate;
            },
            setCustom(recipeId) {
                if (currentAutoId && helper._usedRecipeIds[currentAutoId]) {
                    delete helper._usedRecipeIds[currentAutoId];
                    currentAutoId = null;
                }
                let normalized = String(recipeId).trim();
                helper._usedRecipeIds[normalized] = true;
                currentId = normalized;
                customLocked = true;
                recipe.id(normalized);
                return normalized;
            },
            getId() {
                return currentId || recipe.getId();
            }
        };

        controller.refresh();
        return controller;
    }
};
