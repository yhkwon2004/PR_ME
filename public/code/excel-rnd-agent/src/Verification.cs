namespace ExcelRndAgent;

public static class VerificationEngine
{
    public static VerificationResult Verify(Claim claim, IReadOnlyDictionary<string, Evidence> evidenceById, WorkbookSnapshot currentSnapshot)
    {
        var evidence = claim.EvidenceIds.Where(evidenceById.ContainsKey).Select(id => evidenceById[id]).ToArray();
        if (evidence.Length == 0)
        {
            return Result(claim, VerificationStatus.NOT_FOUND, "no_evidence", "No cited workbook evidence was found.");
        }

        if (evidence.SelectMany(item => item.Cells).Any(cell => currentSnapshot.FindCell(cell.Sheet, cell.Address)?.ValueHash != cell.ValueHash))
        {
            return Result(claim, VerificationStatus.STALE, "cell_hash_compare", "At least one cited cell changed or disappeared.");
        }

        var values = evidence
            .Select(item => item.QuotedValues.TryGetValue(claim.SourceField, out var value) ? value : null)
            .Where(value => value is not null && value.Type != CellDataType.Empty && !string.IsNullOrWhiteSpace(value.Canonical()))
            .Cast<CellValue>()
            .ToArray();
        if (values.Length == 0)
        {
            return Result(claim, VerificationStatus.NOT_FOUND, "field_lookup", $"Field '{claim.SourceField}' was not present in cited evidence.");
        }

        if (claim.ClaimType == ClaimType.Inference)
        {
            return Result(claim, VerificationStatus.PARTIAL, "evidence_only", "Workbook evidence does not establish causality.");
        }

        if (claim.ClaimType == ClaimType.Aggregate || claim.Aggregate != AggregateOperation.None)
        {
            if (claim.ExpectedValue?.Number is not decimal expected)
            {
                return Result(claim, VerificationStatus.NOT_FOUND, "aggregate_recompute", "The aggregate claim has no numeric expected value.");
            }

            var computed = DeterministicCalculator.Calculate(claim.Aggregate, values);
            var matches = Math.Abs(computed - expected) <= claim.NumericTolerance;
            return Result(
                claim,
                matches ? VerificationStatus.COMPUTED : VerificationStatus.CONFLICT,
                "deterministic_aggregate",
                $"Computed={computed}; expected={expected}; tolerance={claim.NumericTolerance}.");
        }

        var distinct = values.Select(value => $"{value.Type}:{value.Canonical()}").Distinct(StringComparer.OrdinalIgnoreCase).ToArray();
        if (distinct.Length > 1)
        {
            return Result(claim, VerificationStatus.CONFLICT, "distinct_source_values", "Cited workbook values conflict.");
        }

        if (claim.ExpectedValue is null)
        {
            return Result(claim, VerificationStatus.NOT_FOUND, "expected_value", "The claim has no structured expected value.");
        }

        var actual = values[0];
        var supported = claim.ClaimType switch
        {
            ClaimType.Numeric when actual.Number.HasValue && claim.ExpectedValue.Number.HasValue => Math.Abs(actual.Number.Value - claim.ExpectedValue.Number.Value) <= claim.NumericTolerance,
            ClaimType.Date when actual.Date.HasValue && claim.ExpectedValue.Date.HasValue => actual.Date.Value == claim.ExpectedValue.Date.Value,
            ClaimType.Text => SearchEngine.NormalizeText(actual.Canonical()) == SearchEngine.NormalizeText(claim.ExpectedValue.Canonical()),
            _ => false,
        };

        return Result(
            claim,
            supported ? VerificationStatus.SUPPORTED : VerificationStatus.CONFLICT,
            supported ? "exact_value_match" : "value_compare",
            supported ? "The structured claim matches the cited workbook value." : "The structured claim differs from the cited workbook value.");
    }

    private static VerificationResult Result(Claim claim, VerificationStatus status, string method, string details) =>
        new(claim.ClaimId, status, method, details, claim.EvidenceIds);
}
