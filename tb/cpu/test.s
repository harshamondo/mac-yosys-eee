# TurtleMCU test program for tb_cpu.v
# Simple operations in order, each result is sent out with "out" and checked by the testbench
# r0 = 6 and r1 = 3 are the inputs for every ALU operation

.org 0x000
		mvl  r0, 0x06		# r0 = 6
		mvl  r1, 0x03		# r1 = 3

		mv   r2, r0
		add  r2, r1			# 6 + 3
		out  r2				# 0x0009

		mv   r3, r0
		sub  r3, r1			# 6 - 3
		out  r3				# 0x0003

		mv   r4, r0
		and  r4, r1			# 6 & 3
		out  r4				# 0x0002

		mv   r5, r0
		or   r5, r1			# 6 | 3
		out  r5				# 0x0007

		mv   r6, r0
		xor  r6, r1			# 6 ^ 3
		out  r6				# 0x0005

		mv   r7, r0
		shl  r7, r1			# 6 << 3
		out  r7				# 0x0030

		shr  r7, r1			# 0x30 >> 3
		out  r7				# 0x0006

		mvh  r7, 0x12
		mvl  r7, 0x34		# r7 = 0x1234
		out  r7				# 0x1234

		push r7				# stack
		pop  r2
		out  r2				# 0x1234

		clr  r3
		mvh  r3, 0x02		# r3 = 0x0200 (RAM address)
		st   r7, [r3]		# RAM
		ld   r4, [r3]
		out  r4				# 0x1234

		cmp  r0, r1			# 6 - 3 is not zero
		jz   done			# so this jump is not taken
		out  r0				# 0x0006

done:	jmp  done
