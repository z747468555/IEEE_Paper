"""
评估指标模块
实现论文中使用的性能指标：准确率、灵敏度、特异性等
"""

import numpy as np
from sklearn.metrics import confusion_matrix, roc_curve, auc, classification_report


def calculate_confusion_matrix(y_true, y_pred):
    """
    计算混淆矩阵
    
    参数:
        y_true: 真实标签
        y_pred: 预测标签
    
    返回:
        tn, fp, fn, tp
    """
    cm = confusion_matrix(y_true, y_pred)
    tn, fp, fn, tp = cm.ravel()
    return tn, fp, fn, tp


def calculate_sensitivity(y_true, y_pred):
    """
    计算灵敏度 (Sensitivity, Recall, TPR)
    SE = TP / (TP + FN)
    
    在论文中，TP表示正确检测为干净的信号
    """
    tn, fp, fn, tp = calculate_confusion_matrix(y_true, y_pred)
    
    if (tp + fn) == 0:
        return 0.0
    
    sensitivity = tp / (tp + fn)
    return sensitivity


def calculate_specificity(y_true, y_pred):
    """
    计算特异性 (Specificity, TNR)
    SP = TN / (TN + FP)
    
    在论文中，TN表示正确检测为噪声的信号
    """
    tn, fp, fn, tp = calculate_confusion_matrix(y_true, y_pred)
    
    if (tn + fp) == 0:
        return 0.0
    
    specificity = tn / (tn + fp)
    return specificity


def calculate_accuracy(y_true, y_pred):
    """
    计算准确率 (Accuracy)
    AC = (TP + TN) / (TP + TN + FP + FN)
    """
    tn, fp, fn, tp = calculate_confusion_matrix(y_true, y_pred)
    
    total = tp + tn + fp + fn
    if total == 0:
        return 0.0
    
    accuracy = (tp + tn) / total
    return accuracy


def calculate_precision(y_true, y_pred):
    """
    计算精确率 (Precision, PPV)
    Precision = TP / (TP + FP)
    """
    tn, fp, fn, tp = calculate_confusion_matrix(y_true, y_pred)
    
    if (tp + fp) == 0:
        return 0.0
    
    precision = tp / (tp + fp)
    return precision


def calculate_f1_score(y_true, y_pred):
    """
    计算F1分数
    F1 = 2 * (Precision * Recall) / (Precision + Recall)
    """
    precision = calculate_precision(y_true, y_pred)
    sensitivity = calculate_sensitivity(y_true, y_pred)
    
    if (precision + sensitivity) == 0:
        return 0.0
    
    f1 = 2 * (precision * sensitivity) / (precision + sensitivity)
    return f1


def calculate_all_metrics(y_true, y_pred):
    """
    计算所有评估指标
    
    参数:
        y_true: 真实标签
        y_pred: 预测标签
    
    返回:
        指标字典
    """
    metrics = {
        'accuracy': calculate_accuracy(y_true, y_pred),
        'sensitivity': calculate_sensitivity(y_true, y_pred),
        'specificity': calculate_specificity(y_true, y_pred),
        'precision': calculate_precision(y_true, y_pred),
        'f1_score': calculate_f1_score(y_true, y_pred),
    }
    
    # 转换为百分比
    metrics_percent = {k: v * 100 for k, v in metrics.items()}
    
    return metrics_percent


def print_metrics(y_true, y_pred, dataset_name="Test"):
    """
    打印评估指标
    
    参数:
        y_true: 真实标签
        y_pred: 预测标签
        dataset_name: 数据集名称
    """
    metrics = calculate_all_metrics(y_true, y_pred)
    
    print(f"\n{'='*60}")
    print(f"{dataset_name} 数据集评估结果")
    print(f"{'='*60}")
    print(f"准确率 (AC):     {metrics['accuracy']:.2f}%")
    print(f"灵敏度 (SE):     {metrics['sensitivity']:.2f}%")
    print(f"特异性 (SP):     {metrics['specificity']:.2f}%")
    print(f"精确率 (Prec):   {metrics['precision']:.2f}%")
    print(f"F1分数:          {metrics['f1_score']:.2f}%")
    print(f"{'='*60}\n")
    
    # 打印混淆矩阵
    tn, fp, fn, tp = calculate_confusion_matrix(y_true, y_pred)
    print("混淆矩阵:")
    print(f"              预测干净    预测噪声")
    print(f"实际干净        {tp:<10d}  {fn:<10d}")
    print(f"实际噪声        {fp:<10d}  {tn:<10d}")
    print()
    
    return metrics


def plot_confusion_matrix(y_true, y_pred, save_path=None):
    """
    绘制混淆矩阵
    
    参数:
        y_true: 真实标签
        y_pred: 预测标签
        save_path: 保存路径（可选）
    """
    try:
        import matplotlib.pyplot as plt
        import seaborn as sns
        
        cm = confusion_matrix(y_true, y_pred)
        
        plt.figure(figsize=(8, 6))
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', 
                   xticklabels=['干净', '噪声'],
                   yticklabels=['干净', '噪声'])
        plt.ylabel('真实标签')
        plt.xlabel('预测标签')
        plt.title('混淆矩阵')
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"混淆矩阵已保存到: {save_path}")
        
        plt.show()
        
    except ImportError:
        print("需要安装matplotlib和seaborn来绘制混淆矩阵")


def plot_roc_curve(y_true, y_pred_proba, save_path=None):
    """
    绘制ROC曲线
    
    参数:
        y_true: 真实标签
        y_pred_proba: 预测概率
        save_path: 保存路径（可选）
    """
    try:
        import matplotlib.pyplot as plt
        
        fpr, tpr, thresholds = roc_curve(y_true, y_pred_proba)
        roc_auc = auc(fpr, tpr)
        
        plt.figure(figsize=(8, 6))
        plt.plot(fpr, tpr, color='darkorange', lw=2,
                label=f'ROC曲线 (AUC = {roc_auc:.3f})')
        plt.plot([0, 1], [0, 1], color='navy', lw=2, linestyle='--',
                label='随机分类器')
        plt.xlim([0.0, 1.0])
        plt.ylim([0.0, 1.05])
        plt.xlabel('假阳性率 (FPR)')
        plt.ylabel('真阳性率 (TPR)')
        plt.title('ROC曲线')
        plt.legend(loc="lower right")
        plt.grid(alpha=0.3)
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"ROC曲线已保存到: {save_path}")
        
        plt.show()
        
        return roc_auc
        
    except ImportError:
        print("需要安装matplotlib来绘制ROC曲线")
        return None


def generate_classification_report(y_true, y_pred, save_path=None):
    """
    生成分类报告
    
    参数:
        y_true: 真实标签
        y_pred: 预测标签
        save_path: 保存路径（可选）
    """
    report = classification_report(y_true, y_pred, 
                                  target_names=['干净', '噪声'],
                                  digits=4)
    
    print("\n分类报告:")
    print(report)
    
    if save_path:
        with open(save_path, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"分类报告已保存到: {save_path}")
    
    return report


def compare_models(results_dict, metric='accuracy'):
    """
    比较多个模型的性能
    
    参数:
        results_dict: 模型结果字典 {'model_name': metrics_dict}
        metric: 要比较的指标
    """
    print(f"\n{'='*80}")
    print(f"模型性能比较 - {metric.upper()}")
    print(f"{'='*80}")
    print(f"{'模型名称':<30} {'AC (%)':<12} {'SE (%)':<12} {'SP (%)':<12}")
    print(f"{'-'*80}")
    
    for model_name, metrics in results_dict.items():
        ac = metrics.get('accuracy', 0)
        se = metrics.get('sensitivity', 0)
        sp = metrics.get('specificity', 0)
        print(f"{model_name:<30} {ac:<12.2f} {se:<12.2f} {sp:<12.2f}")
    
    print(f"{'='*80}\n")


def calculate_model_size(model):
    """
    计算模型大小（KB）
    
    参数:
        model: Keras模型
    
    返回:
        模型大小（KB）
    """
    import tempfile
    import os
    import time
    
    # 保存到临时文件（使用新的.keras格式）
    with tempfile.NamedTemporaryFile(suffix='.keras', delete=False) as tmp_file:
        tmp_path = tmp_file.name
    
    try:
        model.save(tmp_path)
        size_bytes = os.path.getsize(tmp_path)
        size_kb = size_bytes / 1024
        return size_kb
    finally:
        # Windows兼容的文件删除
        if os.path.exists(tmp_path):
            time.sleep(0.1)  # 短暂延迟确保文件完全释放
            try:
                os.remove(tmp_path)
            except PermissionError:
                time.sleep(0.5)
                try:
                    os.remove(tmp_path)
                except:
                    pass  # 忽略清理失败


def measure_inference_time(model, test_data, num_iterations=100):
    """
    测量推理时间
    
    参数:
        model: 模型
        test_data: 测试数据（单个样本）
        num_iterations: 迭代次数
    
    返回:
        平均时间（ms）和标准差（ms）
    """
    import time
    
    times = []
    
    # 预热
    for _ in range(10):
        _ = model.predict(test_data, verbose=0)
    
    # 实际测量
    for _ in range(num_iterations):
        start_time = time.time()
        _ = model.predict(test_data, verbose=0)
        end_time = time.time()
        times.append((end_time - start_time) * 1000)  # 转换为毫秒
    
    mean_time = np.mean(times)
    std_time = np.std(times)
    
    return mean_time, std_time



