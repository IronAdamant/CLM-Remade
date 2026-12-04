Scriptname A1ALMMGEF_SummonAlliesEffect extends ActiveMagicEffect
{CLM 2.2 Callin' in a Favour: a timed effect on the wearer. Places Count allies (Ally: an actor or leveled actor)
beside them, on the player's side, and removes them when the effect ends.}

Form       Property Ally                 const auto mandatory
Faction    Property AllyFaction          const auto mandatory
ActorValue Property Aggression           const auto mandatory
ActorValue Property Confidence           const auto mandatory
int        Property Count        = 2     const auto
Actor[] Helpers

Event OnEffectStart(Actor akTarget, Actor akCaster)
	Helpers = new Actor[0]
	int i = 0
	while (i < Count)
		Actor a = akTarget.PlaceAtMe(Ally) as Actor
		if (a)
			a.MoveTo(akTarget, 150.0 * (i + 1), 100.0, 0.0)
			a.AddToFaction(AllyFaction)
			a.SetValue(Aggression, 1)
			a.SetValue(Confidence, 4)
			a.SetPlayerTeammate(true, false)
			a.EvaluatePackage()
			Helpers.Add(a)
		endif
		i += 1
	endwhile
	Log("called " + Helpers.Length + " allies")
EndEvent

Event OnEffectFinish(Actor akTarget, Actor akCaster)
	int i = 0
	while (Helpers && i < Helpers.Length)
		Actor a = Helpers[i]
		if (a)
			a.SetPlayerTeammate(false)
			if (!a.IsDead())
				a.Disable(true)
				a.Delete()
			endif
		endif
		i += 1
	endwhile
	Log("allies left")
EndEvent

; testing traces for the debug recorder (debug/build_recorder.py); release builds strip them with their calls
Function Log(string asText) DebugOnly
	Debug.TraceUser("CLM", GetBaseObject() + " on " + GetTargetActor() + ": " + asText)
EndFunction
