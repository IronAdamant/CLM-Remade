Scriptname A1ALMMGEF_OnHitNovaEffect extends ActiveMagicEffect
{CLM 2.2 Stinkin' and Cold Shoulder. When the wearer is hit by anything (at or below LowHealthPercentage health,
1.0 = any; with a ChanceToCast roll; then waits Cooldown seconds), NovaSpell is cast on every living actor hostile to
them within Radius. ActorTypes are the actor type keywords searched. Runs from a perk's ability, so several pieces
still give one effect.}

ActorValue Property Health                         const auto mandatory
Spell      Property NovaSpell                      const auto mandatory
Keyword[]  Property ActorTypes                     const auto mandatory
float      Property Radius               = 350.0   const auto
float      Property ChanceToCast         = 1.0     const auto
float      Property LowHealthPercentage  = 1.0     const auto
float      Property Cooldown             = 30.0    const auto
int                 TimerID              = 1       const
bool                OnCooldown           = false

Event OnEffectStart(Actor akTarget, Actor akCaster)
	RegisterForHitEvent(akTarget)
	Log("started")
EndEvent

Event OnHit(ObjectReference akTarget, ObjectReference akAggressor, Form akSource, Projectile akProjectile, bool abPowerAttack, bool abSneakAttack, bool abBashAttack, bool abHitBlocked, string apMaterial)
	Actor wearer = akTarget as Actor
	if (!OnCooldown && wearer && akAggressor != akTarget && wearer.GetValuePercentage(Health) <= LowHealthPercentage && ChanceToCast >= Utility.RandomFloat(0.0, 1.0))
		OnCooldown = true
		StartTimer(Cooldown, TimerID)
		Actor[] struck = new Actor[0]
		int k = 0
		while (k < ActorTypes.Length)
			ObjectReference[] near = wearer.FindAllReferencesWithKeyword(ActorTypes[k], Radius)
			int i = 0
			while (i < near.Length)
				Actor a = near[i] as Actor
				if (a && a != wearer && struck.Find(a) < 0 && !a.IsDead() && a.IsHostileToActor(wearer))
					struck.Add(a)
					NovaSpell.Cast(wearer, a)
				endif
				i += 1
			endwhile
			k += 1
		endwhile
		Log("hit by " + akAggressor + ": cast " + NovaSpell + " on " + struck.Length + " nearby")
	endif
	RegisterForHitEvent(akTarget)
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
