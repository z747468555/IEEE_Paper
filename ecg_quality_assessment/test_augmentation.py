"""
测试数据增强功能
验证滤波步骤是否正确实现
"""

import numpy as np
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from utils.data_augmentation import ECGDataAugmenter, generate_synthetic_noise
from utils.signal_processing import compute_derivative_ecg
from utils.preprocessing import normalize_signal


def test_noise_generation_with_filter():
    """测试带滤波的噪声生成"""
    print("="*70)
    print("测试1: 噪声信号生成（带滤波）")
    print("="*70)
    
    # 创建测试数据
    np.random.seed(42)
    clean_signal = np.random.randn(1800)  # 5秒@360Hz
    clean_signal = normalize_signal(clean_signal, method='zero_mean')
    
    # 创建噪声信号
    noise_signals = {
        'ma': generate_synthetic_noise('ma', 1800, num_segments=5, fs=360),
        'bw': generate_synthetic_noise('bw', 1800, num_segments=5, fs=360),
        'em': generate_synthetic_noise('em', 1800, num_segments=5, fs=360)
    }
    
    # 创建增强器
    augmenter = ECGDataAugmenter(
        noise_attenuation_factors=[0.3, 0.6, 0.9],
        clean_augmentation_factors=[0.001, 0.002, 0.003, 0.004],
        fs=360
    )
    
    # 测试带滤波
    print("\n测试：apply_filter=True（论文方法）")
    noisy_sigs_filtered, labels = augmenter.generate_noisy_signals(
        [clean_signal],
        noise_signals,
        apply_filter=True
    )
    
    print(f"✓ 生成噪声信号数量: {len(noisy_sigs_filtered)}")
    print(f"  预期: 3种噪声 × 3个衰减因子 + 2种工频 × 3个衰减因子 = 15")
    print(f"  实际: {len(noisy_sigs_filtered)}")
    
    # 检查信号特性
    sample_sig = noisy_sigs_filtered[0]
    print(f"\n信号特性:")
    print(f"  形状: {sample_sig.shape}")
    print(f"  范围: [{sample_sig.min():.3f}, {sample_sig.max():.3f}]")
    print(f"  均值: {sample_sig.mean():.6f} (应该接近0)")
    print(f"  标准差: {sample_sig.std():.3f}")
    
    # 测试不带滤波（对比）
    print("\n测试：apply_filter=False（对比）")
    noisy_sigs_unfiltered, _ = augmenter.generate_noisy_signals(
        [clean_signal],
        noise_signals,
        apply_filter=False
    )
    
    # 比较
    diff = np.abs(noisy_sigs_filtered[0] - noisy_sigs_unfiltered[0]).mean()
    print(f"✓ 滤波前后差异: {diff:.6f}")
    print(f"  (应该 > 0，表示滤波确实生效)")
    
    if len(noisy_sigs_filtered) == 15 and diff > 0:
        print("\n✅ 测试通过：噪声生成和滤波正常工作")
        return True
    else:
        print("\n❌ 测试失败")
        return False


def test_clean_signal_augmentation():
    """测试干净信号增强"""
    print("\n" + "="*70)
    print("测试2: 干净信号增强")
    print("="*70)
    
    np.random.seed(42)
    clean_signal = np.random.randn(1800)
    clean_signal = normalize_signal(clean_signal, method='zero_mean')
    
    augmenter = ECGDataAugmenter()
    
    # 增强
    augmented_sigs, labels = augmenter.augment_clean_signals([clean_signal])
    
    print(f"✓ 生成信号数量: {len(augmented_sigs)}")
    print(f"  预期: 1(原始) + 4(增强因子) = 5")
    print(f"  实际: {len(augmented_sigs)}")
    
    # 检查第一个是原始信号
    is_original = np.allclose(augmented_sigs[0], clean_signal)
    print(f"\n第一个信号是否为原始信号: {is_original}")
    
    # 检查增强信号与原始信号的差异
    for i in range(1, len(augmented_sigs)):
        diff = np.abs(augmented_sigs[i] - clean_signal).mean()
        print(f"  增强{i}与原始差异: {diff:.6f}")
    
    if len(augmented_sigs) == 5 and is_original:
        print("\n✅ 测试通过：干净信号增强正常工作")
        return True
    else:
        print("\n❌ 测试失败")
        return False


def test_balanced_dataset_creation():
    """测试平衡数据集创建"""
    print("\n" + "="*70)
    print("测试3: 平衡数据集创建")
    print("="*70)
    
    np.random.seed(42)
    
    # 创建少量测试数据
    n_samples = 3
    clean_signals = [normalize_signal(np.random.randn(1800)) for _ in range(n_samples)]
    
    noise_signals = {
        'ma': generate_synthetic_noise('ma', 1800, 2),
        'bw': generate_synthetic_noise('bw', 1800, 2),
    }
    
    augmenter = ECGDataAugmenter(
        noise_attenuation_factors=[0.3, 0.6],  # 简化测试
        clean_augmentation_factors=[0.001, 0.002]
    )
    
    # 创建数据集
    print("\n创建平衡数据集（带滤波）...")
    X, y = augmenter.create_balanced_dataset(
        clean_signals,
        noise_signals,
        balance=True,
        apply_filter=True  # 论文方法
    )
    
    print(f"\n数据集信息:")
    print(f"  总样本数: {len(X)}")
    print(f"  干净信号: {np.sum(y == 0)} (标签=0)")
    print(f"  噪声信号: {np.sum(y == 1)} (标签=1)")
    print(f"  信号形状: {X.shape}")
    print(f"  标签形状: {y.shape}")
    
    # 检查平衡
    n_clean = np.sum(y == 0)
    n_noisy = np.sum(y == 1)
    balance_ratio = min(n_clean, n_noisy) / max(n_clean, n_noisy)
    print(f"\n平衡比率: {balance_ratio:.2f} (1.0为完全平衡)")
    
    if balance_ratio > 0.9 and len(X) > 0:
        print("\n✅ 测试通过：数据集创建正常")
        return True
    else:
        print("\n❌ 测试失败")
        return False


def test_derivative_ecg():
    """测试导数ECG计算"""
    print("\n" + "="*70)
    print("测试4: 导数ECG计算")
    print("="*70)
    
    np.random.seed(42)
    signal = np.random.randn(1800)
    
    # 计算导数
    decg = compute_derivative_ecg(signal)
    
    print(f"原始信号形状: {signal.shape}")
    print(f"导数ECG形状: {decg.shape}")
    print(f"长度一致: {len(signal) == len(decg)}")
    
    # 验证导数计算
    # d[n] = y[n+1] - y[n]
    manual_deriv = np.diff(signal)
    manual_deriv = np.append(manual_deriv, 0)  # 补0
    
    is_correct = np.allclose(decg, manual_deriv)
    print(f"导数计算正确: {is_correct}")
    
    if len(decg) == len(signal) and is_correct:
        print("\n✅ 测试通过：导数ECG计算正确")
        return True
    else:
        print("\n❌ 测试失败")
        return False


def test_complete_pipeline():
    """测试完整流程"""
    print("\n" + "="*70)
    print("测试5: 完整数据增强流程")
    print("="*70)
    
    print("\n模拟完整流程：")
    print("1. 加载干净信号")
    print("2. 加载噪声数据")
    print("3. 生成噪声信号（带滤波）")
    print("4. 增强干净信号")
    print("5. 创建平衡数据集")
    print("6. 计算导数ECG")
    
    np.random.seed(42)
    
    # 步骤1-2: 准备数据
    clean_signals = [normalize_signal(np.random.randn(1800)) for _ in range(5)]
    noise_signals = {
        'ma': generate_synthetic_noise('ma', 1800, 3),
        'bw': generate_synthetic_noise('bw', 1800, 3),
        'em': generate_synthetic_noise('em', 1800, 3)
    }
    
    # 步骤3-5: 数据增强
    augmenter = ECGDataAugmenter()
    X, y = augmenter.create_balanced_dataset(
        clean_signals,
        noise_signals,
        apply_filter=True  # 论文方法
    )
    
    print(f"\n✓ 数据集创建完成: {len(X)} 个样本")
    
    # 步骤6: 计算导数ECG
    X_decg = np.array([compute_derivative_ecg(sig) for sig in X])
    
    print(f"✓ 导数ECG计算完成: {X_decg.shape}")
    
    # 检查用于CNN输入的形状
    X_cnn = np.expand_dims(X_decg, axis=-1)  # 添加通道维度
    print(f"✓ CNN输入形状: {X_cnn.shape} (samples, length, channels)")
    
    # 验证
    expected_shape = (len(X), 1800, 1)
    if X_cnn.shape == expected_shape:
        print(f"\n✅ 测试通过：完整流程正常，输出形状正确")
        return True
    else:
        print(f"\n❌ 测试失败：预期 {expected_shape}，实际 {X_cnn.shape}")
        return False


def main():
    """运行所有测试"""
    print("\n" + "="*70)
    print("数据增强模块测试")
    print("验证论文方法实现的正确性")
    print("="*70)
    
    tests = [
        ("噪声生成（带滤波）", test_noise_generation_with_filter),
        ("干净信号增强", test_clean_signal_augmentation),
        ("平衡数据集创建", test_balanced_dataset_creation),
        ("导数ECG计算", test_derivative_ecg),
        ("完整流程", test_complete_pipeline)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n❌ 测试异常: {e}")
            import traceback
            traceback.print_exc()
            results.append((test_name, False))
    
    # 总结
    print("\n" + "="*70)
    print("测试总结")
    print("="*70)
    
    for test_name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{status} - {test_name}")
    
    passed = sum(1 for _, r in results if r)
    total = len(results)
    
    print(f"\n总计: {passed}/{total} 个测试通过")
    
    if passed == total:
        print("\n🎉 所有测试通过！数据增强模块工作正常。")
        print("可以放心使用进行论文复现。")
    else:
        print("\n⚠️  部分测试失败，请检查实现。")
    
    print("="*70 + "\n")


if __name__ == '__main__':
    main()



