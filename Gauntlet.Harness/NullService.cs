using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;

namespace Gauntlet.Harness;

// A stand-in for any game or Dalamud service the headless run never really needs: every call does
// nothing and returns an empty answer. Specific members can be given answers by name.
public class NullService : DispatchProxy
{
    public Dictionary<string, Func<object?[]?, object?>> Answers = new();
    public Type Of = typeof(object);
    public static readonly HashSet<string> Missed = new();

    public static T Create<T>(Dictionary<string, Func<object?[]?, object?>>? answers = null) where T : class
        => (T)Create(typeof(T), answers);

    public static object Create(Type t, Dictionary<string, Func<object?[]?, object?>>? answers = null)
    {
        var create = typeof(DispatchProxy).GetMethods().First(m => m.Name == "Create" && m.IsGenericMethod && m.GetGenericArguments().Length == 2)
            .MakeGenericMethod(t, typeof(NullService));
        var p = (NullService)create.Invoke(null, null)!;
        p.Of = t;
        if (answers != null) p.Answers = answers;
        return p;
    }

    protected override object? Invoke(MethodInfo? m, object?[]? args)
    {
        if (m == null) return null;
        if (Answers.TryGetValue(m.Name, out var a)) return a(args);
        lock (Missed) Missed.Add($"{Of.Name}.{m.Name}");
        return Empty(m.ReturnType);
    }

    public static object? Empty(Type t)
    {
        if (t == typeof(void)) return null;
        if (t == typeof(string)) return "";
        if (t.IsArray) return Array.CreateInstance(t.GetElementType()!, 0);
        if (t == typeof(System.Threading.Tasks.Task)) return System.Threading.Tasks.Task.CompletedTask;
        if (t.IsGenericType && t.GetGenericTypeDefinition() == typeof(System.Threading.Tasks.Task<>))
            return typeof(System.Threading.Tasks.Task).GetMethod("FromResult")!.MakeGenericMethod(t.GetGenericArguments()[0]).Invoke(null, [Empty(t.GetGenericArguments()[0])]);
        if (t.IsGenericType && t.GetGenericArguments().Length == 1 && typeof(IEnumerable).IsAssignableFrom(t) && t.IsInterface)
            return Array.CreateInstance(t.GetGenericArguments()[0], 0);
        if (t == typeof(DirectoryInfo)) return Program.ConfigDir;
        if (t == typeof(FileInfo)) return new FileInfo(Path.Combine(Program.ConfigDir.FullName, "Gauntlet.json"));
        if (t.IsGenericType && t.GetGenericTypeDefinition() == typeof(IEnumerator<>))
            return ((IEnumerable)Array.CreateInstance(t.GetGenericArguments()[0], 0)).GetEnumerator();
        if (t.IsValueType) return Activator.CreateInstance(t);
        return null;
    }
}
