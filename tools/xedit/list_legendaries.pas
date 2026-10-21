{
  CLM: list every legendary object mod (OMOD whose editor ID or attach point mentions Legendary) in every loaded
  plugin: legendaries.tsv (one line per record) and legendaries_data.txt (each record's decoded DATA). Read-only.
  Feeds docs/legendaries/ (see its README).

      python -m ack xedit run "<CLM repo>/tools/xedit/list_legendaries.pas" "Custom Legendary Modifications Remade.esp"
}
unit CLMListLegendaries;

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

function Clean(s: string): string;
begin
  Result := StringReplace(StringReplace(StringReplace(s, #13, ' ', [rfReplaceAll]), #10, ' ', [rfReplaceAll]), #9, ' ', [rfReplaceAll]);
end;

function Initialize: integer;
var
  i, j: integer;
  f, g, rec, d: IInterface;
  edid, ap: string;
  lines, full, done: TStringList;
begin
  lines := TStringList.Create;
  full := TStringList.Create;
  lines.Add('file'#9'formid'#9'edid'#9'name'#9'description'#9'attach_point'#9'form_type');
  for i := 0 to FileCount - 1 do begin
    f := FileByIndex(i);
    g := GroupBySignature(f, 'OMOD');
    if not Assigned(g) then
      Continue;
    for j := 0 to ElementCount(g) - 1 do begin
      rec := ElementByIndex(g, j);
      if Signature(rec) <> 'OMOD' then
        Continue;
      edid := EditorID(rec);
      ap := GetElementEditValues(rec, 'DATA\Attach Point');
      if (Pos('legendary', LowerCase(edid)) = 0) and (Pos('legendary', LowerCase(ap)) = 0) then
        Continue;
      lines.Add(GetFileName(f) + #9 + IntToHex(FormID(rec), 8) + #9 + edid + #9 +
        Clean(GetElementEditValues(rec, 'FULL')) + #9 + Clean(GetElementEditValues(rec, 'DESC')) + #9 + ap + #9 +
        GetElementEditValues(rec, 'DATA\Form Type'));
      full.Add('==== ' + GetFileName(f) + ' ' + IntToHex(FormID(rec), 8) + ' ' + edid);
      d := ElementBySignature(rec, 'DATA');
      if Assigned(d) then
        DumpElement(full, 0, d);
      full.Add('');
    end;
  end;
  lines.SaveToFile(OutDir + 'legendaries.tsv');
  full.SaveToFile(OutDir + 'legendaries_data.txt');
  done := TStringList.Create;
  done.Add(IntToStr(lines.Count - 1) + ' legendaries listed');
  done.SaveToFile(OutDir + 'DONE.txt');
  done.Free;
  lines.Free;
  full.Free;
  Result := 0;
end;

end.
