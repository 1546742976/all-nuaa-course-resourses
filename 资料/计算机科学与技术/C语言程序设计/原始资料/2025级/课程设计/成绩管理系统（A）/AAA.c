#define _CRT_SECURE_NO_WARNINGS
#include<stdio.h>
#include<stdlib.h>
#include<string.h>
#include<time.h>
typedef struct
{
	char xh[10]; /*学号*/
	char xm[20]; /*姓名*/
	char xb[3];  /*性别*/
	int nl;      /*年龄*/
}Student;
typedef struct
{
	char kh[10]; /*课号*/
	char km[25]; /*课程名*/
	float  xf;   /*课程学分，为一个浮点数*/
}Course;
typedef struct
{
	char xh[10]; /*学号*/
	char kh[10]; /*课程号*/
	float  cj;   /*成绩，浮点数*/
}Select;
typedef struct
{
	char xh[10]; /*学号*/
	char xm[20]; /*姓名*/
	float cj[30];/*各门课程成绩*/
	float zpj;   /*加权平均分*/
	float zxf;   /*总学分*/
}Score;
static Student g_slist[20];
static int g_scount = 0;
static Course g_clist[30];
static int g_ccount = 0;
static Select g_sclist[600];
static int g_sccount = 0;
static Score g_cjlist[20];
static int g_cjcount = 0;
void init(Student slist[], int* scount, Course clist[], int* ccount, Select sclist[], int* sccount);
int create_cjlist(Select sclist[], int sccount, Course clist[], int ccount, Student slist[], int scount, Score cjlist[]);
void disp_stud(Student slist[], int scount);
void disp_course(Course clist[], int ccount);
void disp_cjlist(Score cjlist[], int cjcount, Course clist[], int ccount, Student slist[], int scount);
void sort_slist(Student slist[], int scount);
void sort_clist(Course clist[], int ccount);
void sort_cjlist(Score cjlist[], int cjcount);
int input_stud(Student slist[], int scount);
int input_course(Course clist[], int ccount);
int input_select(Select sclist[], int sccount);
int delete_stud(Student slist[], int scount);
int delete_course(Course clist[], int ccount);
int delete_select(Select sclist[], int sccount);
void query_stud(Student slist[], int scount);
void query_course(Course clist[], int ccount);
void query_cjlist(Score cjlist[], int cjcount, Course clist[], int ccount, Student slist[], int scount);
void write_to_file1(Student slist[], int scount, Course clist[], int ccount, Select sclist[], int sccount);
void write_to_file2(Score cjlist[], int cjcount, Course clist[], int ccount, Student slist[], int scount);
int menu_select();
int menu2_select();
int menu3_select();
int menu4_select();
int menu5_select();
void flush_stdin(void);
void get_time_str(char* buf);
int main()
{
	int choice, subchoice;
	printf("******** 欢迎使用学生成绩管理系统 ********\n");
	for (; ; )
	{
		choice = menu_select();
		switch (choice)
		{
		case 1:
			printf("*****导入初始数据*****\n");
			init(g_slist, &g_scount, g_clist, &g_ccount, g_sclist, &g_sccount);
			g_cjcount = create_cjlist(g_sclist, g_sccount, g_clist, g_ccount, g_slist, g_scount, g_cjlist);
			sort_cjlist(g_cjlist, g_cjcount);
			printf("文件信息导入完成\n");
			system("pause");
			break;
		case 2:
			printf("*****显示所有数据*****\n");
			subchoice = menu2_select();
			switch (subchoice)
			{
			case 1:
				sort_slist(g_slist, g_scount);
				disp_stud(g_slist, g_scount);
				break;
			case 2:
				sort_clist(g_clist, g_ccount);
				disp_course(g_clist, g_ccount);
				break;
			case 3:
				g_cjcount = create_cjlist(g_sclist, g_sccount, g_clist, g_ccount, g_slist, g_scount, g_cjlist);
				sort_cjlist(g_cjlist, g_cjcount);
				disp_cjlist(g_cjlist, g_cjcount, g_clist, g_ccount, g_slist, g_scount);
				break;
			}
			system("pause");
			break;
		case 3:
			printf("*****输入记录*****\n");
			subchoice = menu3_select();
			switch (subchoice)
			{
			case 1:
				g_scount = input_stud(g_slist, g_scount);
				g_cjcount = create_cjlist(g_sclist, g_sccount, g_clist, g_ccount, g_slist, g_scount, g_cjlist);
				sort_cjlist(g_cjlist, g_cjcount);
				break;
			case 2:
				g_ccount = input_course(g_clist, g_ccount);
				break;
			case 3:
				g_sccount = input_select(g_sclist, g_sccount);
				g_cjcount = create_cjlist(g_sclist, g_sccount, g_clist, g_ccount, g_slist, g_scount, g_cjlist);
				sort_cjlist(g_cjlist, g_cjcount);
				break;
			}
			system("pause");
			break;
		case 4:
			printf("*****按条件删除记录*****\n");
			subchoice = menu4_select();
			switch (subchoice)
			{
			case 1:
				g_scount = delete_stud(g_slist, g_scount);
				printf("\n还剩下%d个学生记录\n", g_scount);
				break;
			case 2:
				g_ccount = delete_course(g_clist, g_ccount);
				printf("\n还剩下%d个课程记录\n", g_ccount);
				break;
			case 3:
				g_sccount = delete_select(g_sclist, g_sccount);
				printf("\n还剩下%d个选课记录\n", g_sccount);
				break;
			}
			system("pause");
			break;
		case 5:
			printf("*****查询信息*****\n");
			subchoice = menu5_select();
			switch (subchoice)
			{
			case 1:
				query_stud(g_slist, g_scount);
				break;
			case 2:
				query_course(g_clist, g_ccount);
				break;
			case 3:
				g_cjcount = create_cjlist(g_sclist, g_sccount, g_clist, g_ccount, g_slist, g_scount, g_cjlist);
				sort_cjlist(g_cjlist, g_cjcount);
				query_cjlist(g_cjlist, g_cjcount, g_clist, g_ccount, g_slist, g_scount);
				break;
			}
			system("pause");
			break;
		case 6:
			printf("*****批量导出数据*****\n");
			g_cjcount = create_cjlist(g_sclist, g_sccount, g_clist, g_ccount, g_slist, g_scount, g_cjlist);
			sort_cjlist(g_cjlist, g_cjcount);
			write_to_file1(g_slist, g_scount, g_clist, g_ccount, g_sclist, g_sccount);
			write_to_file2(g_cjlist, g_cjcount, g_clist, g_ccount, g_slist, g_scount);
			printf("数据导出完成\n");
			system("pause");
			break;
		case 0:
			printf("*****Goodbye!*****\n");
			system("pause");
			exit(0);
		}
		system("cls");
	}
	return 0;
}
void flush_stdin(void)
{
	int c;
	while ((c = getchar()) != '\n' && c != EOF)
		;
}
void get_time_str(char* buf)
{
	time_t t;
	struct tm* p;
	t = time(NULL);
	p = localtime(&t);
	sprintf(buf, "%04d%02d%02d%02d%02d%02d",
		p->tm_year + 1900, p->tm_mon + 1, p->tm_mday,
		p->tm_hour, p->tm_min, p->tm_sec);
}
int menu_select()
{
	char c;
	do {
		system("cls");
		printf("【请填写学号】-【请填写姓名】 C语言课设\n");
		printf("请选择一项功能:\n");
		printf("1. 导入初始数据\n");
		printf("2. 显示所有数据\n");
		printf("3. 输入记录\n");
		printf("4. 按条件删除记录\n");
		printf("5. 查询信息\n");
		printf("6. 批量导出数据\n");
		printf("0. 退出系统\n");
		c = getchar();
		flush_stdin();
	} while (c < '0' || c>'6');
	return(c - '0');
}
int menu2_select()
{
	char c;
	do {
		system("cls");
		printf("请选择:\n");
		printf("1. 显示所有学生信息\n");
		printf("2. 显示所有课程信息\n");
		printf("3. 显示所有成绩单信息\n");
		c = getchar();
		flush_stdin();
	} while (c < '1' || c>'3');
	return(c - '0');
}
int menu3_select()
{
	char c;
	do {
		system("cls");
		printf("请选择:\n");
		printf("1. 输入学生信息\n");
		printf("2. 输入课程信息\n");
		printf("3. 输入选课信息\n");
		c = getchar();
		flush_stdin();
	} while (c < '1' || c>'3');
	return(c - '0');
}
int menu4_select()
{
	char c;
	do {
		system("cls");
		printf("请选择:\n");
		printf("1. 删除学生记录\n");
		printf("2. 删除课程记录\n");
		printf("3. 删除选课记录\n");
		c = getchar();
		flush_stdin();
	} while (c < '1' || c>'3');
	return(c - '0');
}
int menu5_select()
{
	char c;
	do {
		system("cls");
		printf("请选择:\n");
		printf("1. 查询学生记录\n");
		printf("2. 查询课程记录\n");
		printf("3. 查询成绩单\n");
		c = getchar();
		flush_stdin();
	} while (c < '1' || c>'3');
	return(c - '0');
}
void init(Student slist[], int* scount, Course clist[], int* ccount, Select sclist[], int* sccount)
{
	FILE* fs, * fc, * fsc;
	int ret;
	*scount = 0;
	*ccount = 0;
	*sccount = 0;
	fs = fopen("slist.txt", "r");
	fc = fopen("clist.txt", "r");
	fsc = fopen("sclist.txt", "r");
	if (fs == NULL || fc == NULL || fsc == NULL)
	{
		printf("文件打开失败！\n");
		if (fs) fclose(fs);
		if (fc) fclose(fc);
		if (fsc) fclose(fsc);
		return;
	}
	while ((ret = fscanf(fs, "%s %s %s %d", slist[*scount].xh, slist[*scount].xm, slist[*scount].xb, &slist[*scount].nl)) == 4) (*scount)++;
	while ((ret = fscanf(fc, "%s %s %f", clist[*ccount].kh, clist[*ccount].km, &clist[*ccount].xf)) == 3) (*ccount)++;
	while ((ret = fscanf(fsc, "%s %s %f", sclist[*sccount].xh, sclist[*sccount].kh, &sclist[*sccount].cj)) == 3) (*sccount)++;
	fclose(fs);
	fclose(fc);
	fclose(fsc);
}
int create_cjlist(Select sclist[], int sccount, Course clist[], int ccount, Student slist[], int scount, Score cjlist[])
{
	int i, j, k;
	float sum_score_xf;
	for (i = 0; i < scount; i++)
	{
		strcpy(cjlist[i].xh, slist[i].xh);
		strcpy(cjlist[i].xm, slist[i].xm);
		for (k = 0; k < ccount; k++)
			cjlist[i].cj[k] = -1.0f;
		sum_score_xf = 0.0f;
		cjlist[i].zxf = 0.0f;
		for (j = 0; j < sccount; j++)
		{
			if (strcmp(sclist[j].xh, slist[i].xh) == 0)
			{
				for (k = 0; k < ccount; k++)
				{
					if (strcmp(sclist[j].kh, clist[k].kh) == 0)
					{
						cjlist[i].cj[k] = sclist[j].cj;
						if (sclist[j].cj >= 0.0f)
						{
							sum_score_xf += sclist[j].cj * clist[k].xf;
							cjlist[i].zxf += clist[k].xf;
						}
						break;
					}
				}
			}
		}
		if (cjlist[i].zxf > 0.0f)
			cjlist[i].zpj = sum_score_xf / cjlist[i].zxf;
		else
			cjlist[i].zpj = 0.0f;
	}
	return scount;
}
void disp_stud(Student slist[], int scount)
{
	int i, page;
	page = 0;
	while (page * 10 < scount)
	{
		system("cls");
		printf("%-12s%-10s%-8s%-6s\n", "学号", "姓名", "性别", "年龄");
		for (i = page * 10; i < (page + 1) * 10 && i < scount; i++)
		{
			printf("%-12s%-10s%-8s%-6d\n", slist[i].xh, slist[i].xm, slist[i].xb, slist[i].nl);
		}
		page++;
		if (page * 10 < scount)
		{
			printf("按任意键继续...");
			flush_stdin();
			getchar();
		}
	}
}
void disp_course(Course clist[], int ccount)
{
	int i, page;
	page = 0;
	while (page * 10 < ccount)
	{
		system("cls");
		printf("%-10s%-16s%-8s\n", "课号", "课程名", "学分");
		for (i = page * 10; i < (page + 1) * 10 && i < ccount; i++)
		{
			printf("%-10s%-16s%-8.2f\n", clist[i].kh, clist[i].km, clist[i].xf);
		}
		page++;
		if (page * 10 < ccount)
		{
			printf("按任意键继续...");
			flush_stdin();
			getchar();
		}
	}
}
void disp_cjlist(Score cjlist[], int cjcount, Course clist[], int ccount, Student slist[], int scount)
{
	int i, page, j;
	(void)slist;
	(void)scount;
	page = 0;
	while (page * 10 < cjcount)
	{
		system("cls");
		printf("%-6s%-12s%-8s", "名次", "学号", "姓名");
		for (j = 0; j < ccount; j++)
			printf("%-12s", clist[j].km);
		printf("%-12s%-10s\n", "加权平均分", "总学分");
		for (i = page * 10; i < (page + 1) * 10 && i < cjcount; i++)
		{
			printf("%-6d%-12s%-8s", i + 1, cjlist[i].xh, cjlist[i].xm);
			for (j = 0; j < ccount; j++)
			{
				if (cjlist[i].cj[j] >= 0.0f)
					printf("%-12.2f", cjlist[i].cj[j]);
				else
					printf("%-12s", "-");
			}
			printf("%-12.2f%-10.2f\n", cjlist[i].zpj, cjlist[i].zxf);
		}
		page++;
		if (page * 10 < cjcount)
		{
			printf("按任意键继续...");
			flush_stdin();
			getchar();
		}
	}
}
void sort_slist(Student slist[], int scount)
{
	int i, j;
	Student temp;
	for (i = 0; i < scount - 1; i++)
	{
		for (j = 0; j < scount - 1 - i; j++)
		{
			if (strcmp(slist[j].xh, slist[j + 1].xh) > 0)
			{
				temp = slist[j];
				slist[j] = slist[j + 1];
				slist[j + 1] = temp;
			}
		}
	}
}
void sort_clist(Course clist[], int ccount)
{
	int i, j;
	Course temp;
	for (i = 0; i < ccount - 1; i++)
	{
		for (j = 0; j < ccount - 1 - i; j++)
		{
			if (strcmp(clist[j].kh, clist[j + 1].kh) > 0)
			{
				temp = clist[j];
				clist[j] = clist[j + 1];
				clist[j + 1] = temp;
			}
		}
	}
}
void sort_cjlist(Score cjlist[], int cjcount)
{
	int i, j;
	Score temp;
	for (i = 0; i < cjcount - 1; i++)
	{
		for (j = 0; j < cjcount - 1 - i; j++)
		{
			if (cjlist[j].zpj < cjlist[j + 1].zpj)
			{
				temp = cjlist[j];
				cjlist[j] = cjlist[j + 1];
				cjlist[j + 1] = temp;
			}
		}
	}
}
int input_stud(Student slist[], int scount)
{
	int i;
	char xh[16], xm[20], xb[8], ans;
	int nl;
	printf("请输入学生信息(学号 姓名 性别 年龄)，输入 0 结束：\n");
	while (scount < 20) {
		scanf("%15s", xh);
		if (strcmp(xh, "0") == 0) break;
		scanf("%19s %7s %d", xm, xb, &nl);
		for (i = 0; i < scount; i++)
		{
			if (strcmp(slist[i].xh, xh) == 0)
			{
				printf("学号 %s 已存在，是否替换？(y/n): ", xh);
				flush_stdin();
				ans = getchar();
				flush_stdin();
				if (ans != 'y' && ans != 'Y')
					goto next_stud;
				strcpy(slist[i].xm, xm);
				strcpy(slist[i].xb, xb);
				slist[i].nl = nl;
				goto next_stud;
			}
		}
		strcpy(slist[scount].xh, xh);
		strcpy(slist[scount].xm, xm);
		strcpy(slist[scount].xb, xb);
		slist[scount].nl = nl;
		scount++;
	next_stud:
		printf("是否继续输入？(y/n): ");
		flush_stdin();
		ans = getchar();
		flush_stdin();
		if (ans != 'y' && ans != 'Y') break;
	}
	return scount;
}
int input_course(Course clist[], int ccount)
{
	int i;
	char kh[16], km[32], ans;
	float xf;
	printf("请输入课程信息记录(课号 课程名 学分)，输入 0 结束：\n");
	while (ccount < 30) {
		scanf("%15s", kh);
		if (strcmp(kh, "0") == 0) break;
		scanf("%31s %f", km, &xf);
		for (i = 0; i < ccount; i++)
		{
			if (strcmp(clist[i].kh, kh) == 0)
			{
				printf("课号 %s 已存在，是否替换？(y/n): ", kh);
				flush_stdin();
				ans = getchar();
				flush_stdin();
				if (ans != 'y' && ans != 'Y')
					goto next_course;
				strcpy(clist[i].km, km);
				clist[i].xf = xf;
				goto next_course;
			}
		}
		strcpy(clist[ccount].kh, kh);
		strcpy(clist[ccount].km, km);
		clist[ccount].xf = xf;
		ccount++;
	next_course:
		printf("是否继续输入？(y/n): ");
		flush_stdin();
		ans = getchar();
		flush_stdin();
		if (ans != 'y' && ans != 'Y') break;
	}
	return ccount;
}
int input_select(Select sclist[], int sccount)
{
	int i;
	char xh[16], kh[16], ans;
	float cj;
	int xh_ok, kh_ok;
	printf("请输入选课记录(学号 课号 成绩)，输入 0 结束：\n");
	while (sccount < 600) {
		scanf("%15s", xh);
		if (strcmp(xh, "0") == 0) break;
		scanf("%15s %f", kh, &cj);
		if (cj < -1.0f || cj > 120.0f)
		{
			printf("成绩超出范围(-1~120)，请重新输入。\n");
			continue;
		}
		xh_ok = 0;
		for (i = 0; i < g_scount; i++)
		{
			if (strcmp(g_slist[i].xh, xh) == 0) { xh_ok = 1; break; }
		}
		if (!xh_ok)
		{
			printf("学号 %s 不在学生表中，请重新输入。\n", xh);
			continue;
		}
		kh_ok = 0;
		for (i = 0; i < g_ccount; i++)
		{
			if (strcmp(g_clist[i].kh, kh) == 0) { kh_ok = 1; break; }
		}
		if (!kh_ok)
		{
			printf("课号 %s 不在课程表中，请重新输入。\n", kh);
			continue;
		}
		for (i = 0; i < sccount; i++)
		{
			if (strcmp(sclist[i].xh, xh) == 0 && strcmp(sclist[i].kh, kh) == 0)
			{
				printf("选课记录(学号=%s, 课号=%s)已存在，是否替换？(y/n): ", xh, kh);
				flush_stdin();
				ans = getchar();
				flush_stdin();
				if (ans != 'y' && ans != 'Y')
					goto next_select;
				sclist[i].cj = cj;
				goto next_select;
			}
		}
		strcpy(sclist[sccount].xh, xh);
		strcpy(sclist[sccount].kh, kh);
		sclist[sccount].cj = cj;
		sccount++;
	next_select:
		printf("是否继续输入？(y/n): ");
		flush_stdin();
		ans = getchar();
		flush_stdin();
		if (ans != 'y' && ans != 'Y') break;
	}
	return sccount;
}
int delete_stud(Student slist[], int scount)
{
	int i, j, k;
	char key[20], ans;
	printf("请输入要删除的学生的学号或姓名：\n");
	scanf("%s", key);
	flush_stdin();
	for (i = 0; i < scount; i++)
	{
		if (strcmp(slist[i].xh, key) == 0 || strcmp(slist[i].xm, key) == 0)
		{
			printf("确认删除 学号=%s 姓名=%s ? (y/n): ", slist[i].xh, slist[i].xm);
			flush_stdin();
			ans = getchar();
			flush_stdin();
			if (ans != 'y' && ans != 'Y') continue;
			for (k = 0; k < g_sccount; k++)
			{
				if (strcmp(g_sclist[k].xh, slist[i].xh) == 0)
				{
					for (j = k; j < g_sccount - 1; j++)
						g_sclist[j] = g_sclist[j + 1];
					g_sccount--;
					k--;
				}
			}
			for (j = i; j < scount - 1; j++)
				slist[j] = slist[j + 1];
			scount--;
			i--;
		}
	}
	g_scount = scount;
	g_cjcount = create_cjlist(g_sclist, g_sccount, g_clist, g_ccount, g_slist, g_scount, g_cjlist);
	sort_cjlist(g_cjlist, g_cjcount);
	return scount;
}
int delete_course(Course clist[], int ccount)
{
	int i, j, k;
	char key[25], ans;
	printf("请输入要删除的课程的课程号或课程名：\n");
	scanf("%s", key);
	flush_stdin();
	for (i = 0; i < ccount; i++)
	{
		if (strcmp(clist[i].kh, key) == 0 || strcmp(clist[i].km, key) == 0)
		{
			printf("确认删除 课号=%s 课名=%s ? (y/n): ", clist[i].kh, clist[i].km);
			flush_stdin();
			ans = getchar();
			flush_stdin();
			if (ans != 'y' && ans != 'Y') continue;
			for (k = 0; k < g_sccount; k++)
			{
				if (strcmp(g_sclist[k].kh, clist[i].kh) == 0)
				{
					for (j = k; j < g_sccount - 1; j++)
						g_sclist[j] = g_sclist[j + 1];
					g_sccount--;
					k--;
				}
			}
			for (j = i; j < ccount - 1; j++)
				clist[j] = clist[j + 1];
			ccount--;
			i--;
		}
	}
	g_ccount = ccount;
	g_cjcount = create_cjlist(g_sclist, g_sccount, g_clist, g_ccount, g_slist, g_scount, g_cjlist);
	sort_cjlist(g_cjlist, g_cjcount);
	return ccount;
}
int delete_select(Select sclist[], int sccount)
{
	int i, j;
	char xh[16], ans;
	printf("请输入要删除选课记录的学生学号：\n");
	scanf("%15s", xh);
	flush_stdin();
	for (i = 0; i < sccount; i++)
	{
		if (strcmp(sclist[i].xh, xh) == 0)
		{
			printf("确认删除 学号=%s 课号=%s ? (y/n): ", sclist[i].xh, sclist[i].kh);
			flush_stdin();
			ans = getchar();
			flush_stdin();
			if (ans != 'y' && ans != 'Y') continue;
			for (j = i; j < sccount - 1; j++)
				sclist[j] = sclist[j + 1];
			sccount--;
			i--;
		}
	}
	g_sccount = sccount;
	g_cjcount = create_cjlist(g_sclist, sccount, g_clist, g_ccount, g_slist, g_scount, g_cjlist);
	sort_cjlist(g_cjlist, g_cjcount);
	return sccount;
}
void query_stud(Student slist[], int scount)
{
	int i;
	char key[20];
	printf("请输入要查询的学生的学号或姓名：\n");
	scanf("%s", key);
	flush_stdin();
	printf("%-12s%-10s%-8s%-6s\n", "学号", "姓名", "性别", "年龄");
	for (i = 0; i < scount; i++)
	{
		if (strcmp(slist[i].xh, key) == 0 || strcmp(slist[i].xm, key) == 0)
		{
			printf("%-12s%-10s%-8s%-6d\n", slist[i].xh, slist[i].xm, slist[i].xb, slist[i].nl);
		}
	}
}
void query_course(Course clist[], int ccount)
{
	int i;
	char key[25];
	printf("请输入要查询的课程的课程号或课程名：\n");
	scanf("%s", key);
	flush_stdin();
	printf("%-10s%-16s%-8s\n", "课号", "课程名", "学分");
	for (i = 0; i < ccount; i++)
	{
		if (strcmp(clist[i].kh, key) == 0 || strcmp(clist[i].km, key) == 0)
		{
			printf("%-10s%-16s%-8.2f\n", clist[i].kh, clist[i].km, clist[i].xf);
		}
	}
}
void query_cjlist(Score cjlist[], int cjcount, Course clist[], int ccount, Student slist[], int scount)
{
	int i, j;
	char xh[16];
	(void)slist;
	(void)scount;
	printf("请输入要查询成绩单的学生学号：\n");
	scanf("%15s", xh);
	flush_stdin();
	printf("%-6s%-12s%-8s", "名次", "学号", "姓名");
	for (i = 0; i < ccount; i++)
		printf("%-12s", clist[i].km);
	printf("%-12s%-10s\n", "加权平均分", "总学分");
	for (i = 0; i < cjcount; i++)
	{
		if (strcmp(cjlist[i].xh, xh) == 0)
		{
			printf("%-6d%-12s%-8s", i + 1, cjlist[i].xh, cjlist[i].xm);
			for (j = 0; j < ccount; j++)
			{
				if (cjlist[i].cj[j] >= 0.0f)
					printf("%-12.2f", cjlist[i].cj[j]);
				else
					printf("%-12s", "-");
			}
			printf("%-12.2f%-10.2f\n", cjlist[i].zpj, cjlist[i].zxf);
			break;
		}
	}
}
void write_to_file1(Student slist[], int scount, Course clist[], int ccount, Select sclist[], int sccount)
{
	char ts[32], fname[80];
	FILE* fp;
	int i;
	get_time_str(ts);
	sprintf(fname, "student%s.txt", ts);
	fp = fopen(fname, "w");
	if (fp != NULL)
	{
		for (i = 0; i < scount; i++)
			fprintf(fp, "%s %s %s %d\n", slist[i].xh, slist[i].xm, slist[i].xb, slist[i].nl);
		fclose(fp);
	}
	sprintf(fname, "course%s.txt", ts);
	fp = fopen(fname, "w");
	if (fp != NULL)
	{
		for (i = 0; i < ccount; i++)
			fprintf(fp, "%s %s %.2f\n", clist[i].kh, clist[i].km, clist[i].xf);
		fclose(fp);
	}
	sprintf(fname, "select%s.txt", ts);
	fp = fopen(fname, "w");
	if (fp != NULL)
	{
		for (i = 0; i < sccount; i++)
			fprintf(fp, "%s %s %.2f\n", sclist[i].xh, sclist[i].kh, sclist[i].cj);
		fclose(fp);
	}
}
void write_to_file2(Score cjlist[], int cjcount, Course clist[], int ccount, Student slist[], int scount)
{
	char ts[32], fname[80];
	FILE* fp;
	int i, j, k;
	char xb[3];
	get_time_str(ts);
	sprintf(fname, "score%s.txt", ts);
	fp = fopen(fname, "w");
	if (fp == NULL)
	{
		printf("无法打开文件！\n");
		return;
	}
	fprintf(fp, "名次\t学号\t姓名\t性别\t");
	for (i = 0; i < ccount; i++)
		fprintf(fp, "%s\t", clist[i].km);
	fprintf(fp, "加权平均分\t总学分\n");
	for (i = 0; i < cjcount; i++)
	{
		strcpy(xb, "");
		for (k = 0; k < scount; k++)
		{
			if (strcmp(slist[k].xh, cjlist[i].xh) == 0)
			{
				strcpy(xb, slist[k].xb);
				break;
			}
		}
		fprintf(fp, "%d\t%s\t%s\t%s\t", i + 1, cjlist[i].xh, cjlist[i].xm, xb);
		for (j = 0; j < ccount; j++)
		{
			if (cjlist[i].cj[j] >= 0.0f)
				fprintf(fp, "%.2f\t", cjlist[i].cj[j]);
			else
				fprintf(fp, "-\t");
		}
		fprintf(fp, "%.2f\t%.2f\n", cjlist[i].zpj, cjlist[i].zxf);
	}
	fclose(fp);
}
