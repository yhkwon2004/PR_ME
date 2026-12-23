using System.Globalization;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using ExcelDna.Integration;
using ExcelRndAgent;

namespace ExcelRndAgent.AddIn;

internal sealed class ExcelSelectionAdapter : IWorkbookAdapter
{
    private const int MaxCells = 10_000;
    private const int MaxTextCharacters = 1_000_000;

    public static WorkbookScope GetCurrentScope()
    {
        dynamic application = ExcelDnaUtil.Application;
        dynamic selection = application.Selection ?? throw new InvalidOperationException("Excel에서 셀 범위를 선택하세요.");
        if ((int)selection.Areas.Count != 1)
        {
            throw new InvalidOperationException("연속된 셀 범위 하나만 선택하세요.");
        }

        dynamic range = selection;
        dynamic sheet = range.Worksheet;
        dynamic workbook = sheet.Parent;
        return new WorkbookScope((string)workbook.FullName, (string)sheet.Name, (string)range.Address[false, false]);
    }

    public Task<WorkbookSnapshot> CaptureAsync(WorkbookScope scope, CancellationToken cancellationToken = default)
    {
        cancellationToken.ThrowIfCancellationRequested();
        dynamic application = ExcelDnaUtil.Application;
        dynamic workbook = application.ActiveWorkbook ?? throw new InvalidOperationException("열린 워크북이 없습니다.");
        var fullName = (string)workbook.FullName;
        if (!SamePath(fullName, scope.WorkbookPath))
        {
            throw new UnauthorizedAccessException("활성 워크북이 사용자가 선택한 워크북과 다릅니다.");
        }

        dynamic sheet = workbook.ActiveSheet;
        var sheetName = (string)sheet.Name;
        if (scope.Sheet is null || !string.Equals(sheetName, scope.Sheet, StringComparison.OrdinalIgnoreCase) || scope.Range is null)
        {
            throw new UnauthorizedAccessException("활성 시트 또는 범위가 허용 scope와 다릅니다.");
        }

        dynamic range = sheet.Range[scope.Range];
        var rowCount = (int)range.Rows.Count;
        var columnCount = (int)range.Columns.Count;
        if (rowCount < 2)
        {
            throw new InvalidOperationException("첫 행 헤더와 한 행 이상의 데이터를 포함해 선택하세요.");
        }

        if (checked(rowCount * columnCount) > MaxCells)
        {
            throw new InvalidOperationException($"선택 범위가 {MaxCells:N0}셀 제한을 초과했습니다.");
        }

        var dateSystem = (bool)workbook.Date1904 ? ExcelDateSystem.Mac1904 : ExcelDateSystem.Windows1900;
        var headers = Enumerable.Range(1, columnCount).Select(column =>
        {
            dynamic headerCell = range.Cells[1, column];
            object? headerValue = headerCell.Text;
            var text = Convert.ToString(headerValue, CultureInfo.CurrentCulture)?.Trim();
            return string.IsNullOrWhiteSpace(text) ? $"열{column}" : text;
        }).ToArray();
        var duplicateHeader = headers
            .GroupBy(header => header, StringComparer.OrdinalIgnoreCase)
            .FirstOrDefault(group => group.Count() > 1)?.Key;
        if (duplicateHeader is not null)
        {
            throw new InvalidOperationException($"중복 헤더 '{duplicateHeader}'가 있습니다. 각 열 헤더를 고유하게 만드세요.");
        }

        var totalTextCharacters = headers.Sum(header => header.Length);
        var filterMode = (bool)sheet.FilterMode;
        var cells = new List<CellRecord>((rowCount - 1) * columnCount);
        for (var row = 2; row <= rowCount; row++)
        {
            cancellationToken.ThrowIfCancellationRequested();
            dynamic firstCell = range.Cells[row, 1];
            object? rowHeaderValue = firstCell.Text;
            var rowHeader = Convert.ToString(rowHeaderValue, CultureInfo.CurrentCulture)?.Trim();
            var rowHeaders = string.IsNullOrWhiteSpace(rowHeader) ? Array.Empty<string>() : new[] { rowHeader };
            for (var column = 1; column <= columnCount; column++)
            {
                dynamic cell = range.Cells[row, column];
                object? numberFormatValue = cell.NumberFormat;
                object? rawObject = cell.Value2;
                object? displayObject = cell.Text;
                object? formulaValue = cell.Formula;
                var numberFormat = Convert.ToString(numberFormatValue, CultureInfo.InvariantCulture) ?? "General";
                var displayValue = Convert.ToString(displayObject, CultureInfo.CurrentCulture) ?? string.Empty;
                var rawValue = ToCellValue(rawObject, displayValue, numberFormat, dateSystem);
                var formulaText = Convert.ToString(formulaValue, CultureInfo.InvariantCulture);
                var formula = formulaText?.StartsWith('=') is true ? formulaText : null;
                var mergedRange = (bool)cell.MergeCells ? Convert.ToString(cell.MergeArea.Address[false, false], CultureInfo.InvariantCulture) : null;
                totalTextCharacters = checked(totalTextCharacters + rawValue.Canonical().Length + displayValue.Length + (formula?.Length ?? 0));
                if (totalTextCharacters > MaxTextCharacters)
                {
                    throw new InvalidOperationException($"선택 범위의 텍스트가 {MaxTextCharacters:N0}자 제한을 초과했습니다.");
                }

                var isHidden = (bool)cell.EntireRow.Hidden;
                cells.Add(CellRecord.Create(
                    sheetName,
                    (string)cell.Address[false, false],
                    rawValue,
                    displayValue.Length == 0 ? rawValue.Canonical() : displayValue,
                    formula,
                    numberFormat,
                    rowHeaders,
                    new[] { headers[column - 1] },
                    isHidden: isHidden,
                    isFilteredOut: filterMode && isHidden,
                    mergedRange: mergedRange));
            }
        }

        var fileName = (string)workbook.Name;
        var workbookId = Integrity.Sha256(string.Join('|', cells.Select(cell => cell.ValueHash)));
        var sourceFileHash = File.Exists(fullName) && (bool)workbook.Saved
            ? HashFile(fullName)
            : Integrity.Sha256($"unsaved:{fullName}:{workbookId}");
        var snapshot = new WorkbookSnapshot(
            workbookId,
            sourceFileHash,
            fileName,
            DateTimeOffset.UtcNow,
            dateSystem,
            [new SheetSnapshot(sheetName, scope.Range, cells)]);
        return Task.FromResult(snapshot);
    }

    private static CellValue ToCellValue(object? value, string displayValue, string numberFormat, ExcelDateSystem dateSystem)
    {
        if (value is null || value is string text && text.Length == 0)
        {
            return CellValue.Empty();
        }

        if (value is bool boolean)
        {
            return CellValue.FromBoolean(boolean);
        }

        if (value is ErrorWrapper)
        {
            return CellValue.FromError(displayValue);
        }

        if (value is DateTime dateTime)
        {
            return CellValue.FromDate(DateOnly.FromDateTime(dateTime));
        }

        if (value is double or float or decimal or int or long or short)
        {
            var number = Convert.ToDecimal(value, CultureInfo.InvariantCulture);
            if (LooksLikeDate(numberFormat))
            {
                return CellValue.FromDate(ExcelDateConverter.FromSerial(decimal.Truncate(number), dateSystem));
            }

            return CellValue.FromNumber(number);
        }

        return CellValue.FromText(Convert.ToString(value, CultureInfo.CurrentCulture) ?? string.Empty);
    }

    private static bool LooksLikeDate(string numberFormat)
    {
        var normalized = numberFormat.ToLowerInvariant();
        return normalized.Contains('y', StringComparison.Ordinal) ||
            normalized.Contains('d', StringComparison.Ordinal) ||
            normalized.Contains("mmm", StringComparison.Ordinal) ||
            normalized.Contains("m/", StringComparison.Ordinal) ||
            normalized.Contains("/m", StringComparison.Ordinal) ||
            normalized.Contains("m-", StringComparison.Ordinal) ||
            normalized.Contains("-m", StringComparison.Ordinal);
    }

    private static string HashFile(string path)
    {
        using var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete);
        var bytes = SHA256.HashData(stream);
        return $"sha256:{Convert.ToHexString(bytes).ToLowerInvariant()}";
    }

    internal static bool SamePath(string left, string right)
    {
        if (!Path.IsPathFullyQualified(left) || !Path.IsPathFullyQualified(right))
        {
            return string.Equals(left, right, StringComparison.OrdinalIgnoreCase);
        }

        return string.Equals(Path.GetFullPath(left), Path.GetFullPath(right), StringComparison.OrdinalIgnoreCase);
    }
}
