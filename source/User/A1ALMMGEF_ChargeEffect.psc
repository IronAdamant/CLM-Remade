Scriptname A1ALMMGEF_ChargeEffect extends ActiveMagicEffect
{CLM 2.2 Charged Up: an instant effect on the target of a melee hit; akCaster is the wielder. The weapon's hidden
perk picks the kind (Apply Combat Hit Spell, conditioned on the wielder's power attack): the effect without Release
runs on a light hit and moves the wielder one charge up (Tiers are the charge abilities; each gives a perk with the
damage bonus for power attacks). The effect with Release runs on a power attack's hit and spends all charge; with
Flash (an explosion without damage) set, a charged release sparks on the target.
Round 2 (2026-12-04): the first two builds never ran (an enchantment condition on "Target" means nothing on a hit).}

Spell[]   Property Tiers           const auto mandatory
bool      Property Release = false const auto
Explosion Property Flash           const auto

Event OnEffectStart(Actor akTarget, Actor akCaster)
	if (!akCaster)
		Log("no caster: nothing done")
		return
	endif
	int current = 0
	int i = 0
	while (i < Tiers.Length)
		if (akCaster.HasSpell(Tiers[i]))
			current = i + 1
		endif
		i += 1
	endwhile
	if (Release)
		i = 0
		while (i < Tiers.Length)
			akCaster.RemoveSpell(Tiers[i])
			i += 1
		endwhile
		if (current > 0 && Flash && akTarget)
			akTarget.PlaceAtMe(Flash)
		endif
		Log("power attack by " + akCaster + ": charges " + current + " -> 0")
	elseif (current < Tiers.Length)
		if (current > 0)
			akCaster.RemoveSpell(Tiers[current - 1])
		endif
		akCaster.AddSpell(Tiers[current], false)
		Log("light hit by " + akCaster + ": charges " + current + " -> " + (current + 1))
	else
		Log("light hit by " + akCaster + ": charges " + current + " -> " + current + " (full)")
	endif
EndEvent

; testing traces for the debug recorder (debug/build_recorder.py); release builds strip them with their calls
Function Log(string asText) DebugOnly
	Debug.TraceUser("CLM", GetBaseObject() + " on " + GetTargetActor() + ": " + asText)
EndFunction
