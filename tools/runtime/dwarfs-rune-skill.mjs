// Authoring-stage compatibility helper. Not loaded by the installed overlay yet.
const sourceOf = doc => doc?._stats?.compendiumSource ?? doc?.flags?.core?.sourceId ?? '';
const canonical = value => String(value ?? '').normalize('NFKC').trim().toLocaleLowerCase('ru');
function nativeActorId(actor) {
  return /^Compendium\.wfrp4e-dwarfs\.actors\.(?:Actor\.)?([A-Za-z0-9]+)$/.exec(sourceOf(actor))?.[1];
}
export function isBoundRunesmithingSkill(skill, actor, bindings) {
  if (skill?.type !== 'skill' || !['runesmithing', 'ковка рун'].includes(canonical(skill.name))) return false;
  const source = sourceOf(skill);
  const match = /^Compendium\.wfrp4e-dwarfs\.items\.(?:Item\.)?([A-Za-z0-9]+)$/.exec(source);
  if (match) return match[1] === bindings.skillId;
  if (source) return false;
  const actorId = nativeActorId(actor);
  return !!actorId && !!bindings.actors?.[actorId]?.includes(skill.id ?? skill._id);
}
function view(target, overrides) {
  return new Proxy(target, {get(object, key) {
    if (Object.hasOwn(overrides, key)) return overrides[key];
    const value = Reflect.get(object, key, object);
    return typeof value === 'function' ? value.bind(object) : value;
  }});
}
export function createRuneUsageAlias(original, bindings) {
  return async function(...args) {
    const item = this.parent;
    const actor = item?.actor;
    const skills = actor?.itemTypes?.skill;
    if (item?.type !== 'wfrp4e-dwarfs.rune' || !Array.isArray(skills)) return original.apply(this, args);
    const candidates = skills.filter(skill => isBoundRunesmithingSkill(skill, actor, bindings));
    if (!candidates.length) return original.apply(this, args);
    const scopedSkills = [...skills];
    Object.defineProperty(scopedSkills, 'find', {value(predicate, thisArg) {
      const found = Array.prototype.find.call(this, predicate, thisArg);
      if (found !== undefined) return found;
      // Probe the legacy English name locally, but return the real skill object.
      for (const skill of candidates) {
        const alias = view(skill, {name:'Runesmithing'});
        if (predicate.call(thisArg, alias, this.indexOf(skill), this)) return skill;
      }
      return undefined;
    }});
    const actorView = view(actor, {itemTypes:{...actor.itemTypes, skill:scopedSkills}});
    const itemView = view(item, {actor:actorView});
    return original.apply(view(this, {parent:itemView}), args);
  };
}
