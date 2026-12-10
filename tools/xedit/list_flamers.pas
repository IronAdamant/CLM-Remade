{
  CLM: research how flamer range works. Read-only. Writes flamers.txt:
  - every PROJ whose type is Flame, or whose editor ID mentions flame/flamer/incinerator (full decoded record)
  - every WEAP whose editor ID mentions flamer/incinerator (full decoded record)
  - every OMOD whose editor ID mentions flamer/incinerator (full decoded DATA)
  - AMMO records that mention flamer/fuel (full record)
  - the distinct weapon OMOD property names used anywhere (to see which properties exist)

      python -m ack xedit run "<CLM repo>/tools/xedit/list_flamers.pas" "Custom Legendary Modifications Remade.esp"
}
unit CLMListFlamers;

const
  OutDir = '{{OUT}}';

procedure DumpElement(sl: TStringList; aIndent: Integer; e: IInterface);
var
  i: Integer;
  v: string;
begin
  v := GetEditValue(e);
  if v <> '' then
    sl.Add(StringOfChar(' ', aIndent * 2) + Name(e) + ' = ' + v)
  else
    sl.Add(StringOfChar(' ', aIndent * 2) + Name(e));
  for i := 0 to ElementCount(e) - 1 do
    DumpElement(sl, aIndent + 1, ElementByIndex(e, i));
end;

function Mentions(s: string): boolean;
begin
  s := LowerCase(s);
  Result := (Pos('flame', s) > 0) or (Pos('incinerat', s) > 0) or (Pos('napalm', s) > 0);
end;

procedure DumpGroup(sl: TStringList; f: IInterface; sig: string; props: TStringList);
var
  g, rec, d, ps, p: IInterface;
  j, k: integer;
  edid, ptype: string;
  want: boolean;
begin
  g := GroupBySignature(f, sig);
  if not Assigned(g) then
    Exit;
  for j := 0 to ElementCount(g) - 1 do begin
    rec := ElementByIndex(g, j);
    if Signature(rec) <> sig then
      Continue;
    edid := EditorID(rec);
    want := Mentions(edid) or Mentions(GetElementEditValues(rec, 'FULL'));
    if sig = 'PROJ' then begin
      ptype := GetElementEditValues(rec, 'DNAM\Type');
      if Pos('Flame', ptype) > 0 then
        want := true;
    end;
    if (sig = 'AMMO') and (Pos('fuel', LowerCase(edid)) > 0) then
      want := true;
    if sig = 'OMOD' then begin
      ps := ElementByPath(rec, 'DATA\Properties');
      if Assigned(ps) and (GetElementEditValues(rec, 'DATA\Form Type') = 'Weapon') then
        for k := 0 to ElementCount(ps) - 1 do begin
          p := ElementByIndex(ps, k);
          if props.IndexOf(GetElementEditValues(p, 'Property')) < 0 then
            props.Add(GetElementEditValues(p, 'Property'));
        end;
    end;
    if not want then
      Continue;
    sl.Add('==== ' + sig + ' ' + GetFileName(f) + ' ' + IntToHex(FormID(rec), 8) + ' ' + edid);
    DumpElement(sl, 0, rec);
    sl.Add('');
  end;
end;

function Initialize: integer;
var
  i: integer;
  f: IInterface;
  sl, props, done: TStringList;
begin
  sl := TStringList.Create;
  props := TStringList.Create;
  props.Sorted := false;
  for i := 0 to FileCount - 1 do begin
    f := FileByIndex(i);
    DumpGroup(sl, f, 'PROJ', props);
    DumpGroup(sl, f, 'AMMO', props);
    DumpGroup(sl, f, 'WEAP', props);
    DumpGroup(sl, f, 'OMOD', props);
  end;
  sl.SaveToFile(OutDir + 'flamers.txt');
  props.Sort;
  props.SaveToFile(OutDir + 'weapon_omod_properties.txt');
  done := TStringList.Create;
  done.Add('ok');
  done.SaveToFile(OutDir + 'DONE.txt');
  done.Free;
  sl.Free;
  props.Free;
  Result := 0;
end;

end.
