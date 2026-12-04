Scriptname A1ALMMGEF_ReloadNovaEffect extends ActiveMagicEffect
{CLM 2.2 Shockin' Reloads: on the wielder. When they reload, NovaSpell is cast on every living actor hostile to them
within Radius, at most once every Cooldown seconds. Animation event names are case-sensitive and not documented, so
it listens for the likely names and takes the first that arrives (the recorder's trace shows which one did).}

Spell     Property NovaSpell            const auto mandatory
Keyword[] Property ActorTypes           const auto mandatory
float     Property Radius     = 280.0   const auto
float     Property Cooldown   = 10.0    const auto
int                TimerID    = 1       const
Actor Owner
bool  OnCooldown = false

Event OnEffectStart(Actor akTarget, Actor akCaster)
	Owner = akTarget
	RegisterForAnimationEvent(akTarget, "reloadStateEnter")
	RegisterForAnimationEvent(akTarget, "reloadComplete")
	RegisterForAnimationEvent(akTarget, "ReloadComplete")
	RegisterForAnimationEvent(akTarget, "reloadStart")
EndEvent

Event OnEffectFinish(Actor akTarget, Actor akCaster)
	UnregisterForAnimationEvent(akTarget, "reloadStateEnter")
	UnregisterForAnimationEvent(akTarget, "reloadComplete")
	UnregisterForAnimationEvent(akTarget, "ReloadComplete")
	UnregisterForAnimationEvent(akTarget, "reloadStart")
	Owner = None
EndEvent

Event OnAnimationEvent(ObjectReference akSource, string asEventName)
	Log("animation event " + asEventName + " (cooldown " + OnCooldown + ")")
	if (OnCooldown || !Owner)
		return
	endif
	OnCooldown = true
	StartTimer(Cooldown, TimerID)
	Actor[] struck = new Actor[0]
	int k = 0
	while (k < ActorTypes.Length)
		ObjectReference[] near = Owner.FindAllReferencesWithKeyword(ActorTypes[k], Radius)
		int i = 0
		while (i < near.Length)
			Actor a = near[i] as Actor
			if (a && a != Owner && struck.Find(a) < 0 && !a.IsDead() && a.IsHostileToActor(Owner))
				struck.Add(a)
				NovaSpell.Cast(Owner, a)
			endif
			i += 1
		endwhile
		k += 1
	endwhile
	Log("shock wave hit " + struck.Length)
EndEvent

Event OnTimer(int aiTimerID)
	if (aiTimerID == TimerID)
		OnCooldown = false
	endif
EndEvent

; testing traces for the debug recorder (debug/build_recorder.py); release builds strip them with their calls
Function Log(string asText) DebugOnly
	Debug.TraceUser("CLM", GetBaseObject() + " on " + GetTargetActor() + ": " + asText)
EndFunction
