Scriptname A1ALMMGEF_OnHitMarkEffect extends ActiveMagicEffect
{CLM 2.2 Snitchin': a cut-down copy of A1ALMMGEF_OnHitArmourEffect. A living actor, hostile to the wearer, that hits
the wearer is marked the way the base game's Recon scope marks: it is added to Targets (the Recon scope quest's
collection of marked targets) and taken out again Seconds later. Up to 8 attackers at once; a new hit by a marked
attacker restarts its time. Runs from a perk's ability, so several pieces with it still give one effect.}

RefCollectionAlias Property Targets          const auto mandatory
float              Property Seconds = 15.0   const auto
Actor[] Marked                               ; slot i uses timer i + 1

Event OnEffectStart(Actor akTarget, Actor akCaster)
	Marked = new Actor[8]
	RegisterForHitEvent(akTarget)
	Log("started")
EndEvent

Event OnEffectFinish(Actor akTarget, Actor akCaster)
	int i = 0
	while (Marked && i < Marked.Length)
		Unmark(i, "effect finished")
		i += 1
	endwhile
	Log("finished")
EndEvent

Event OnHit(ObjectReference akTarget, ObjectReference akAggressor, Form akSource, Projectile akProjectile, bool abPowerAttack, bool abSneakAttack, bool abBashAttack, bool abHitBlocked, string apMaterial)
	Actor wearer = akTarget as Actor
	Actor attacker = akAggressor as Actor
	if (!Marked)
		Marked = new Actor[8]
	endif
	if (wearer && attacker && attacker != wearer && !attacker.IsDead() && attacker.IsHostileToActor(wearer))
		int slot = Marked.Find(attacker)
		if (slot < 0)
			slot = Marked.Find(None)
		endif
		if (slot < 0)
			Log("hit by " + attacker + ": all " + Marked.Length + " marks in use")
		else
			Marked[slot] = attacker
			Targets.AddRef(attacker)
			StartTimer(Seconds, slot + 1)          ; starting a running timer restarts it
			Log("hit by " + attacker + " with " + akSource + ": marked for " + Seconds + " s (slot " + slot + ")")
		endif
	else
		Log("hit by " + akAggressor + " with " + akSource + ": not marked (not a living hostile actor)")
	endif
	RegisterForHitEvent(akTarget)
EndEvent

Event OnTimer(int aiTimerID)
	Unmark(aiTimerID - 1, "time up")
EndEvent

Function Unmark(int aiSlot, string asWhy)
	if (Marked && aiSlot >= 0 && aiSlot < Marked.Length && Marked[aiSlot])
		Actor who = Marked[aiSlot]
		Marked[aiSlot] = None
		CancelTimer(aiSlot + 1)
		Targets.RemoveRef(who)
		Log("mark removed from " + who + " (" + asWhy + ")")
	endif
EndFunction

; testing traces for the debug recorder (debug/build_recorder.py); release builds strip them with their calls
Function Log(string asText) DebugOnly
	Debug.TraceUser("CLM", GetBaseObject() + " on " + GetTargetActor() + ": " + asText)
EndFunction
