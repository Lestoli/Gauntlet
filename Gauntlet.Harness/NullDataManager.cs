using System.Threading;
using System.Threading.Tasks;
using Dalamud.Game;
using Lumina;
using Lumina.Data;
using Lumina.Excel;

namespace Gauntlet.Harness;

// No game files: every sheet is missing. Code on the sim's path reads rows through Natives.Data
// (IGameData, which the harness answers from datamined CSVs); what still asks Lumina gets nothing.
public sealed class NullDataManager : Dalamud.Plugin.Services.IDataManager
{
    public ClientLanguage Language => ClientLanguage.English;
    public GameData GameData => null!;
    public ExcelModule Excel => null!;
    public bool HasModifiedGameDataFiles => false;
    public ExcelSheet<T> GetExcelSheet<T>(ClientLanguage? language = null, string? name = null) where T : struct, IExcelRow<T> => null!;
    public SubrowExcelSheet<T> GetSubrowExcelSheet<T>(ClientLanguage? language = null, string? name = null) where T : struct, IExcelSubrow<T> => null!;
    public FileResource? GetFile(string path) => null;
    public T? GetFile<T>(string path) where T : FileResource => null;
    public Task<T> GetFileAsync<T>(string path, CancellationToken cancellationToken) where T : FileResource => Task.FromException<T>(new System.IO.FileNotFoundException(path));
    public bool FileExists(string path) => false;
}
