# 云原生运维学习助手

一个专为云原生运维方向设计的AI学习助手，支持多模型路由、三种学习模式、进度追踪和报错收录。

> 适合正在学习云原生运维的同学，从零基础到上手工作全覆盖。

## 功能特点

- 🤖 多模型自动路由（DeepSeek + MiMo）
- 📚 三种模式：小白入门 / 工作加速 / 复习考核
- ✅ 学习进度追踪，答题验收才能标记掌握
- 💾 对话历史自动保存，方便复习
- 🔧 报错自动收录，建立个人错误库
- 🌙 深色界面，护眼舒适
- 🖥️ 支持 Windows / macOS / Linux

## 环境要求

- Python 3.10+
- 安装依赖：

```bash
pip install customtkinter
```

## 使用方法

1. 克隆项目

```bash
git clone https://github.com/你的用户名/你的仓库名.git
cd 你的仓库名
```

2. 复制配置文件，填入你的API key

```bash
cp config.json.example config.json
```

3. 编辑`config.json`，填入你的key

```json
{
    "deepseek_key": "你的DeepSeek API key",
    "mimo_key": "你的MiMo API key"
}
```

4. 运行

```bash
python app.py
```

## API Key 获取

- DeepSeek：https://platform.deepseek.com
- MiMo：https://platform.xiaomimimo.com

## 学习路线

覆盖云原生运维完整路径：

- 第一阶段：Linux基础 + 网络基础
- 第二阶段：Docker容器
- 第三阶段：Kubernetes编排
- 第四阶段：运维工具（Ansible / CI/CD / 监控 / 日志）
- 第五阶段：云平台
- 第六阶段：实战项目

## 开源协议

MIT License