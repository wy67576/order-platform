# Python自动化办公：10行代码批量处理Excel文件

> 标签：Python、自动化、办公、Excel

---

## 场景：合并100个Excel文件

每天手动处理Excel文件太累了？用Python一键搞定！

```python
import pandas as pd
import glob

# 找到所有Excel文件
files = glob.glob('data/*.xlsx')

# 读取并合并
dfs = [pd.read_excel(f) for f in files]
result = pd.concat(dfs, ignore_index=True)

# 保存结果
result.to_excel('合并结果.xlsx', index=False)
```

就这5行代码，100个Excel文件秒合并！

## 更多自动化场景

| 场景 | 代码量 | 省时 |
|------|--------|------|
| 批量修改文件名 | 3行 | 90% |
| 批量发送邮件 | 10行 | 95% |
| 自动生成报表 | 20行 | 99% |
| 数据清洗 | 15行 | 85% |

## 快速上手

1. **安装依赖**：`pip install pandas openpyxl`
2. **准备文件**：将所有Excel文件放入 `data/` 文件夹
3. **运行脚本**：执行上述代码即可得到合并结果

### 实用扩展

如果只需要特定列，可以加参数：

```python
dfs = [pd.read_excel(f, usecols=['姓名', '成绩', '日期']) for f in files]
```

如果文件格式不一致，建议先统一表头再合并。

---

*觉得有用的话，欢迎点赞收藏，后续会分享更多Python自动化技巧！*
