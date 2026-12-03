using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Principal;
using System.Threading;
using System.Windows;
using Microsoft.Win32;
using Quicker.Public;

// 纯 Quicker 版 Chrome 替换器（对应 replace_chrome.bat），自动适配不同电脑上的 Chrome 安装位置
public static string Exec(IStepContext context)
{
    bool silent = false;
    try
    {
        object s = context.GetVarValue("silent");
        if (s is bool) silent = (bool)s;
        else if (s != null) bool.TryParse(Convert.ToString(s), out silent);
    }
    catch { }

    string customDir = context.GetVarValue("appDir") as string;
    customDir = string.IsNullOrWhiteSpace(customDir)
        ? null
        : Environment.ExpandEnvironmentVariables(customDir.Trim().Trim('"')).TrimEnd('\\');

    Func<bool> isAdmin = () =>
    {
        using (WindowsIdentity id = WindowsIdentity.GetCurrent())
            return new WindowsPrincipal(id).IsInRole(WindowsBuiltInRole.Administrator);
    };

    Func<string, bool> canWrite = (dir) =>
    {
        try
        {
            string probe = Path.Combine(dir, ".qk_write_" + Guid.NewGuid().ToString("N") + ".tmp");
            using (File.Create(probe, 1, FileOptions.DeleteOnClose)) { }
            return true;
        }
        catch { return false; }
    };

    Func<string> detectChromeDir = () =>
    {
        var candidates = new List<string>();
        Action<string> add = (p) =>
        {
            if (string.IsNullOrWhiteSpace(p)) return;
            p = p.Trim().Trim('"').TrimEnd('\\');
            if (p.Length > 0 && !candidates.Contains(p, StringComparer.OrdinalIgnoreCase)) candidates.Add(p);
        };

        foreach (Process p in Process.GetProcessesByName("chrome"))
        {
            try
            {
                string exe = p.MainModule == null ? null : p.MainModule.FileName;
                if (!string.IsNullOrEmpty(exe)) add(Path.GetDirectoryName(exe));
            }
            catch { }
            finally { p.Dispose(); }
        }

        foreach (string env in new[] { "ProgramFiles", "ProgramFiles(x86)" })
        {
            string root = Environment.GetEnvironmentVariable(env);
            if (!string.IsNullOrEmpty(root)) add(Path.Combine(root, @"Google\Chrome\Application"));
        }
        string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
        if (!string.IsNullOrEmpty(local)) add(Path.Combine(local, @"Google\Chrome\Application"));

        foreach (RegistryView view in new[] { RegistryView.Registry64, RegistryView.Registry32 })
        {
            foreach (RegistryHive hive in new[] { RegistryHive.LocalMachine, RegistryHive.CurrentUser })
            {
                try
                {
                    using (RegistryKey baseKey = RegistryKey.OpenBaseKey(hive, view))
                    using (RegistryKey key = baseKey.OpenSubKey(@"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe"))
                    {
                        if (key == null) continue;
                        string value = key.GetValue(null) as string;
                        if (!string.IsNullOrWhiteSpace(value)) add(Path.GetDirectoryName(value.Trim().Trim('"')));
                    }
                }
                catch { }
            }
        }

        List<string> valid = candidates.Where(c => File.Exists(Path.Combine(c, "chrome.exe"))).ToList();
        string staged = valid.FirstOrDefault(c => File.Exists(Path.Combine(c, "new_chrome.exe")));
        return staged ?? valid.FirstOrDefault();
    };

    Action<string, bool> showToast = (msg, ok) =>
    {
        if (silent || string.IsNullOrEmpty(msg) || Application.Current == null) return;
        Application.Current.Dispatcher.Invoke(() =>
        {
            try
            {
                Window mw = Application.Current.MainWindow;
                if (mw == null) return;
                object notifier = mw.GetType()
                    .GetFields(BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public)
                    .FirstOrDefault(f => f.FieldType.FullName != null && f.FieldType.FullName.Contains("ToastNotifications.Notifier"))
                    ?.GetValue(mw);
                if (notifier == null) return;
                string extName = ok ? "ToastNotifications.Messages.SuccessExtensions" : "ToastNotifications.Messages.ErrorExtensions";
                Type extType = AppDomain.CurrentDomain.GetAssemblies()
                    .SelectMany(a => { try { return a.GetTypes(); } catch { return Type.EmptyTypes; } })
                    .FirstOrDefault(t => t.FullName == extName);
                if (extType == null) return;
                MethodInfo method = extType.GetMethod(ok ? "ShowSuccess" : "ShowError", new[] { notifier.GetType(), typeof(string) });
                if (method != null) method.Invoke(null, new object[] { notifier, msg });
            }
            catch { }
        });
    };

    Func<string, string> finish = (msg) =>
    {
        context.SetVarValue("rtn", msg);
        context.SetVarValue("text", msg);
        showToast(msg, msg.StartsWith("[v]") || msg.StartsWith("[OK]"));
        return msg;
    };

    string appDir = customDir ?? detectChromeDir();
    if (string.IsNullOrWhiteSpace(appDir))
        return finish("[x] 未找到 Chrome 安装目录，请在 appDir 变量中填写。");

    string dst = Path.Combine(appDir, "chrome.exe");
    if (!Directory.Exists(appDir) || !File.Exists(dst))
        return finish("[x] 目录中没有 chrome.exe：" + appDir + "，请检查 appDir 变量。");

    if (!canWrite(appDir) && !isAdmin())
    {
        string flag = Path.Combine(Path.GetTempPath(), "QuickerChromeReplacer.elevated");
        bool recent = false;
        try { recent = File.Exists(flag) && (DateTime.Now - File.GetLastWriteTime(flag)).TotalSeconds < 90; } catch { }
        if (recent)
        {
            try { File.Delete(flag); } catch { }
            context.SetVarValue("errMessage", "仍无管理员权限");
            return finish("[x] 提权后仍无管理员权限，替换未执行。");
        }
        try
        {
            File.WriteAllText(flag, DateTime.Now.ToString("O"));
            string quickerDir = Path.GetDirectoryName(Process.GetCurrentProcess().MainModule.FileName);
            string starter = Path.Combine(quickerDir, "QuickerStarter.exe");
            if (!File.Exists(starter)) starter = @"C:\Program Files\Quicker\QuickerStarter.exe";
            string args = "-c120 \"runaction:" + context.ActionId + "?appDir=" + Uri.EscapeDataString(appDir) + "\"";
            var psi = new ProcessStartInfo(starter, args);
            psi.Verb = "runas";
            psi.UseShellExecute = true;
            Process.Start(psi);
            return finish("[*] 需要管理员权限，已请求提权，请在 UAC 弹窗中确认。");
        }
        catch (Exception ex)
        {
            try { File.Delete(flag); } catch { }
            context.SetVarValue("errMessage", ex.Message);
            return finish("[x] 提权失败：" + ex.Message);
        }
    }

    string src = Path.Combine(appDir, "new_chrome.exe");
    string srcFile = null;

    try
    {
        if (Directory.Exists(src))
        {
            string a = Path.Combine(src, "new_chrome.exe");
            string b = Path.Combine(src, "chrome.exe");
            if (File.Exists(a)) srcFile = a;
            else if (File.Exists(b)) srcFile = b;
        }
        else if (File.Exists(src))
        {
            srcFile = src;
        }

        if (srcFile == null) return finish("[i] 未找到 new_chrome.exe（目录：" + appDir + "），无需处理。");

        string prefix = appDir + "\\";
        Func<Process, bool> belongs = (p) =>
        {
            try { return p.MainModule != null && p.MainModule.FileName.StartsWith(prefix, StringComparison.OrdinalIgnoreCase); }
            catch { return false; }
        };
        Func<Process[]> targets = () =>
            Process.GetProcessesByName("chrome").Concat(Process.GetProcessesByName("chrome_proxy")).Where(belongs).ToArray();

        int tries = 0;
        bool gone = false;
        while (tries <= 15)
        {
            Process[] running = targets();
            if (running.Length == 0) { gone = true; break; }
            foreach (Process p in running)
            {
                try { p.Kill(); }
                catch { }
                finally { p.Dispose(); }
            }
            tries++;
            Thread.Sleep(1000);
        }
        if (!gone) return finish("[x] 无法结束 chrome.exe（可能在其他用户会话中），已中止，未做任何修改。");

        string bak = dst + ".bak";
        if (File.Exists(bak)) bak = dst + ".bak_" + DateTime.Now.ToString("MMddHHmmss");
        try
        {
            File.Move(dst, bak);
        }
        catch (Exception ex)
        {
            context.SetVarValue("errMessage", ex.Message);
            return finish("[x] 备份原 chrome.exe 失败，已中止：" + ex.Message);
        }

        try
        {
            File.Copy(srcFile, dst, true);
        }
        catch (Exception ex)
        {
            string rollback = "已回滚";
            try
            {
                if (File.Exists(dst)) File.Delete(dst);
                File.Move(bak, dst);
            }
            catch { rollback = "回滚也失败，备份位于 " + bak; }
            context.SetVarValue("errMessage", ex.Message);
            return finish("[x] 复制失败（" + ex.Message + "），" + rollback + "。");
        }

        // 替换成功后打开 Chrome。通过 explorer 转交，避免 Quicker 以管理员身份启动导致 Chrome 也被提权。
        string launchMsg;
        try
        {
            Process.Start(new ProcessStartInfo
            {
                FileName = "explorer.exe",
                Arguments = "\"" + dst + "\"",
                UseShellExecute = true
            });
            launchMsg = "，已打开 Chrome";
        }
        catch
        {
            try
            {
                Process.Start(new ProcessStartInfo
                {
                    FileName = dst,
                    WorkingDirectory = appDir,
                    UseShellExecute = true
                });
                launchMsg = "，已打开 Chrome";
            }
            catch (Exception launchEx)
            {
                launchMsg = "，但打开 Chrome 失败：" + launchEx.Message;
            }
        }

        return finish("[v] 替换完成：" + srcFile + " -> " + dst + "（备份：" + bak + "）" + launchMsg);
    }
    catch (Exception ex)
    {
        context.SetVarValue("errMessage", ex.Message);
        return finish("[x] 执行异常：" + ex.Message);
    }
}
